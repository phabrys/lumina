"""Clim mise au repos en pièce vide, puis redémarrage de Home Assistant."""

from datetime import timedelta
import json

import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_mock_service,
    mock_restore_cache_with_extra_data,
)

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.json import JSONEncoder
from homeassistant.util import dt as dt_util

from .common import LIGHT, LUX, PIR, _eid, _entities, _entry, _later, _room, _start
from custom_components.lumina.const import CONF_CLIMATES, DOMAIN

pytestmark = pytest.mark.usefixtures("daytime")

CLIMATE = "climate.salon"
ATTRS = {
    "temperature": 24,
    "preset_mode": "none",
    "preset_modes": ["none", "eco"],
    "min_temp": 16,
    "max_temp": 30,
}
# Ce que Lumina laisse après chaque action : service de retour, état et attributs
LEFT = {
    "off": ("set_hvac_mode", "off", {}),
    "eco": ("set_preset_mode", "cool", {"preset_mode": "eco"}),
    "setback": ("set_temperature", "cool", {"temperature": 26}),
}
APPLIED = {"off": "off", "eco": "eco", "setback": 26}


def _climate(hass: HomeAssistant, state: str, **attrs) -> None:
    hass.states.async_set(CLIMATE, state, {**ATTRS, **attrs})


async def _restarted(
    hass: HomeAssistant, action: str = "off", present: str = "off", **ago
) -> MockConfigEntry:
    """Pièce redémarrée, vide depuis que Lumina a appliqué `action` à la clim."""
    hass.states.async_set(PIR, present)
    hass.states.async_set(LUX, "500")
    hass.states.async_set(LIGHT, "off")
    entry = _entry(hass, **{CONF_CLIMATES: [CLIMATE]})
    room = er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_room_state", config_entry=entry
    )
    saved = {
        "action": action,
        "at": (dt_util.utcnow() - timedelta(**(ago or {"minutes": 10}))).isoformat(),
        "climates": {
            CLIMATE: {
                "hvac_mode": "cool",
                "temperature": 24,
                "preset_mode": "none",
                "applied": APPLIED[action],
            }
        },
    }
    mock_restore_cache_with_extra_data(
        hass, [(State(room.entity_id, "vacant", {"occupied": False}), {"climate_saved": saved})]
    )
    return await _start(hass, entry)


async def _arrive(hass: HomeAssistant) -> None:
    hass.states.async_set(PIR, "on")
    await hass.async_block_till_done()


async def test_reload_keeps_what_was_saved(hass: HomeAssistant, daytime) -> None:
    """De bout en bout : arrêt en pièce vide, rechargement, retour."""
    turn_off = async_mock_service(hass, "climate", "turn_off")
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    hass.states.async_set(PIR, "on")
    hass.states.async_set(LUX, "500")
    hass.states.async_set(LIGHT, "off")
    _climate(hass, "cool")
    entry = await _start(hass, _entry(hass, **{CONF_CLIMATES: [CLIMATE]}))
    hass.states.async_set(PIR, "off")
    await hass.async_block_till_done()
    await _later(hass, seconds=31)
    await _later(hass, seconds=31 + 900)
    assert _entities(turn_off) == [[CLIMATE]]
    _climate(hass, "off")
    # Ce qui est gardé passe par un fichier JSON au redémarrage
    snapshot = entry.runtime_data.climate_snapshot
    assert snapshot is not None
    assert json.loads(json.dumps(snapshot, cls=JSONEncoder)) == snapshot

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _room(hass, entry).attributes["climate_vacant_applied"] == "off"
    daytime.tick(timedelta(minutes=3))  # durée minimale d'arrêt écoulée
    assert set_mode == []
    await _arrive(hass)
    assert _entities(set_mode) == [[CLIMATE]]
    assert set_mode[0].data["hvac_mode"] == "cool"


@pytest.mark.parametrize("action", LEFT)
async def test_each_action_is_undone_on_return(hass: HomeAssistant, action: str) -> None:
    service, state, attrs = LEFT[action]
    calls = async_mock_service(hass, "climate", service)
    _climate(hass, state, **attrs)
    await _restarted(hass, action)
    assert calls == []
    await _arrive(hass)
    assert _entities(calls) == [[CLIMATE]]


async def test_someone_already_there_at_startup(hass: HomeAssistant) -> None:
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    _climate(hass, "off")
    await _restarted(hass, present="on")
    assert _entities(set_mode) == [[CLIMATE]]


async def test_saved_state_expires_after_two_hours(hass: HomeAssistant) -> None:
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    _climate(hass, "off")
    await _restarted(hass, hours=3)
    await _arrive(hass)
    assert set_mode == []


@pytest.mark.parametrize(
    ("action", "state", "attrs"),
    [
        ("off", "heat", {}),
        ("eco", "cool", {"preset_mode": "none"}),
        ("setback", "cool", {"temperature": 21}),
        ("setback", "off", {"temperature": 26}),
    ],
)
async def test_climate_changed_during_the_restart_is_left_alone(
    hass: HomeAssistant, action: str, state: str, attrs: dict
) -> None:
    calls = async_mock_service(hass, "climate", LEFT[action][0])
    _climate(hass, state, **attrs)
    entry = await _restarted(hass, action)
    assert _room(hass, entry).attributes["climate_vacant_applied"] is None
    await _arrive(hass)
    assert calls == []


async def test_climate_restarted_by_hand_still_stops_in_an_empty_room(
    hass: HomeAssistant,
) -> None:
    turn_off = async_mock_service(hass, "climate", "turn_off")
    _climate(hass, "cool")
    await _restarted(hass)
    await _later(hass, seconds=901)
    assert _entities(turn_off) == [[CLIMATE]]


@pytest.mark.parametrize("before", ["absent", "unavailable"])
async def test_slow_climate_is_restored_once_it_answers(hass: HomeAssistant, before: str) -> None:
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    if before == "unavailable":
        hass.states.async_set(CLIMATE, "unavailable")
    await _restarted(hass, present="on")
    assert set_mode == []
    _climate(hass, "off")
    await hass.async_block_till_done()
    assert _entities(set_mode) == [[CLIMATE]]


async def test_paused_climate_is_not_restored(hass: HomeAssistant) -> None:
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    _climate(hass, "off")
    entry = await _restarted(hass)
    await hass.services.async_call(
        "switch",
        "turn_off",
        {"entity_id": _eid(hass, entry, "switch", "auto_climate")},
        blocking=True,
    )
    await _arrive(hass)
    assert set_mode == []


@pytest.mark.parametrize(
    "stored", [None, {}, {"action": "off"}, {"action": "off", "at": "?", "climates": {}}, "x"]
)
async def test_unreadable_saved_state_is_ignored(hass: HomeAssistant, stored: object) -> None:
    _climate(hass, "off")
    hass.states.async_set(PIR, "off")
    entry = _entry(hass, **{CONF_CLIMATES: [CLIMATE]})
    room = er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_room_state", config_entry=entry
    )
    mock_restore_cache_with_extra_data(
        hass, [(State(room.entity_id, "vacant", {}), {"climate_saved": stored})]
    )
    await _start(hass, entry)
    assert _room(hass, entry).attributes["climate_vacant_applied"] is None
