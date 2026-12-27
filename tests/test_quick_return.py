"""Retours rapides : délais des ventilateurs et de la clim, relance différée."""

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_mock_service,
)

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .common import FAN, LIGHT, LUX, PIR, _later, _room, _setup, _switch
from custom_components.lumina.const import CONF_CLIMATES, CONF_FANS

pytestmark = pytest.mark.usefixtures("daytime")

CLIMATE = "climate.salon"
ATTRS = {"temperature": 24, "min_temp": 16, "max_temp": 30}


async def _state(hass: HomeAssistant, entity_id: str, state: str, attrs=None) -> None:
    hass.states.async_set(entity_id, state, attrs)
    await hass.async_block_till_done()


async def _room_with(hass: HomeAssistant, conf: str, entity_id: str, state: str):
    async_mock_service(hass, "homeassistant", "turn_off")
    async_mock_service(hass, "homeassistant", "turn_on")
    async_mock_service(hass, "fan", "turn_on")
    async_mock_service(hass, "climate", "turn_off")
    hass.states.async_set(PIR, "on")
    hass.states.async_set(LUX, "500")
    hass.states.async_set(LIGHT, "off")
    hass.states.async_set(entity_id, state, ATTRS if conf == CONF_CLIMATES else None)
    return await _setup(hass, **{conf: [entity_id]})


async def _leave(hass: HomeAssistant, entry, daytime, attribute: str) -> float:
    """La pièce se vide jusqu'à l'action : délai appliqué, en secondes."""
    left = dt_util.utcnow()
    await _state(hass, PIR, "off")
    daytime.tick(timedelta(seconds=31))
    await _later(hass)
    at = dt_util.parse_datetime(str(_room(hass, entry).attributes[attribute]))
    daytime.move_to(at + timedelta(seconds=1))
    await _later(hass)
    return (at - left).total_seconds()


async def test_fans_learn_from_quick_returns(hass: HomeAssistant, daytime) -> None:
    entries = async_capture_events(hass, "logbook_entry")
    entry = await _room_with(hass, CONF_FANS, FAN, "on")
    delays = []
    for _ in range(5):
        delays.append(await _leave(hass, entry, daytime, "fans_off_at"))
        await _state(hass, FAN, "off")
        daytime.tick(timedelta(minutes=2))
        await _state(hass, PIR, "on")
        await _state(hass, FAN, "on")

    assert delays == pytest.approx([300, 600, 1200, 1800, 1800], abs=2)
    messages = [e.data["message"] for e in entries]
    assert messages.count("retour rapide : ventilateurs arrêtés après 10 min") == 1
    assert _room(hass, entry).attributes["lights_off_delay_factor"] == 1  # chacun le sien


async def test_fans_forget_after_a_long_absence(hass: HomeAssistant, daytime) -> None:
    entry = await _room_with(hass, CONF_FANS, FAN, "on")
    for minutes in (2, 31):
        await _leave(hass, entry, daytime, "fans_off_at")
        await _state(hass, FAN, "off")
        daytime.tick(timedelta(minutes=minutes))
        await _state(hass, PIR, "on")
        await _state(hass, FAN, "on")
    assert await _leave(hass, entry, daytime, "fans_off_at") == pytest.approx(300, abs=2)


async def test_slow_return_keeps_the_fan_delay(hass: HomeAssistant, daytime) -> None:
    entry = await _room_with(hass, CONF_FANS, FAN, "on")
    await _leave(hass, entry, daytime, "fans_off_at")
    await _state(hass, FAN, "off")
    daytime.tick(timedelta(minutes=8))
    await _state(hass, PIR, "on")
    await _state(hass, FAN, "on")
    assert await _leave(hass, entry, daytime, "fans_off_at") == pytest.approx(300, abs=2)


async def test_climate_learns_from_quick_returns(hass: HomeAssistant, daytime) -> None:
    async_mock_service(hass, "climate", "set_hvac_mode")
    entry = await _room_with(hass, CONF_CLIMATES, CLIMATE, "cool")
    delays = []
    for _ in range(4):
        delays.append(await _leave(hass, entry, daytime, "climate_vacant_at"))
        await _state(hass, CLIMATE, "off", ATTRS)
        daytime.tick(timedelta(minutes=8))
        await _state(hass, PIR, "on")
        await _state(hass, CLIMATE, "cool", ATTRS)
    assert delays == pytest.approx([900, 1800, 3600, 3600], abs=2)


async def _just_stopped_climate(hass: HomeAssistant, daytime):
    """Clim arrêtée par Lumina il y a une minute, quelqu'un revient."""
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    entry = await _room_with(hass, CONF_CLIMATES, CLIMATE, "cool")
    await _leave(hass, entry, daytime, "climate_vacant_at")
    await _state(hass, CLIMATE, "off", ATTRS)
    daytime.tick(timedelta(minutes=1))
    await _state(hass, PIR, "on")
    assert set_mode == []
    return entry, set_mode


async def test_climate_restart_waits_for_the_compressor(hass: HomeAssistant, daytime) -> None:
    entries = async_capture_events(hass, "logbook_entry")
    _entry, set_mode = await _just_stopped_climate(hass, daytime)
    daytime.tick(timedelta(minutes=2, seconds=1))
    await _later(hass)
    assert [c.data["hvac_mode"] for c in set_mode] == ["cool"]
    waits = [e for e in entries if "relance la clim dans 2 min" in e.data["message"]]
    assert len(waits) == 1


async def test_gone_again_before_the_climate_restart(hass: HomeAssistant, daytime) -> None:
    _entry, set_mode = await _just_stopped_climate(hass, daytime)
    await _state(hass, PIR, "off")
    daytime.tick(timedelta(seconds=31))
    await _later(hass)
    daytime.tick(timedelta(minutes=5))
    await _later(hass)
    assert set_mode == []  # personne : elle reste arrêtée
    await _state(hass, PIR, "on")
    assert [c.data["hvac_mode"] for c in set_mode] == ["cool"]


@pytest.mark.parametrize("how", ["gesture", "disabled", "unloaded"])
async def test_climate_restart_is_dropped(hass: HomeAssistant, daytime, how: str) -> None:
    entry, set_mode = await _just_stopped_climate(hass, daytime)
    if how == "gesture":
        await _state(hass, CLIMATE, "dry", ATTRS)
    elif how == "disabled":
        await _switch(hass, entry, "auto_climate", on=False)
    else:
        await hass.config_entries.async_unload(entry.entry_id)
    daytime.tick(timedelta(minutes=5))
    await _later(hass)
    assert set_mode == []
