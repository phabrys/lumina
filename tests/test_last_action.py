"""Ce que la pièce publie pour expliquer ses décisions : délais réels, dernière action."""

from datetime import timedelta

import pytest
from pytest_homeassistant_custom_component.common import async_mock_service

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .common import (
    FAN,
    HUMIDITY,
    LIGHT,
    LUX,
    PIR,
    TEMP,
    _later,
    _room,
    _setup,
    _setup_after_restart,
    _switch,
)
from custom_components.lumina.const import (
    CONF_CLIMATES,
    CONF_FANS,
    CONF_HUMIDITY,
    CONF_TEMPERATURE,
)
from custom_components.lumina.messages import ACTIONS, MESSAGES

pytestmark = pytest.mark.usefixtures("daytime")

CLIMATE = "climate.salon"
ATTRS = {"temperature": 24, "min_temp": 16, "max_temp": 30}


async def _state(hass: HomeAssistant, entity_id: str, state: str, attrs=None) -> None:
    hass.states.async_set(entity_id, state, attrs)
    await hass.async_block_till_done()


async def _vacate(hass: HomeAssistant, entry, daytime, attribute: str) -> None:
    await _state(hass, PIR, "off")
    daytime.tick(timedelta(seconds=31))
    await _later(hass)
    at = dt_util.parse_datetime(str(_room(hass, entry).attributes[attribute]))
    daytime.move_to(at + timedelta(seconds=1))
    await _later(hass)


def _start_states(hass: HomeAssistant, present: str = "on", lux: str = "500") -> None:
    hass.states.async_set(PIR, present)
    hass.states.async_set(LUX, lux)
    hass.states.async_set(LIGHT, "off")


def test_actions_are_messages() -> None:
    assert MESSAGES["en"].keys() >= ACTIONS


async def test_last_action_says_what_when_and_why(hass: HomeAssistant, daytime) -> None:
    async_mock_service(hass, "light", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_on")
    _start_states(hass, present="off", lux="10")
    entry = await _setup(hass)
    attrs = _room(hass, entry).attributes
    assert attrs["last_action"] is None
    assert attrs["last_action_at"] is None

    daytime.tick(timedelta(minutes=5))
    await _state(hass, PIR, "on")
    attrs = _room(hass, entry).attributes
    assert attrs["last_action"] == "allume les lumières à 100 % (jour, 10 lx)"
    assert dt_util.parse_datetime(str(attrs["last_action_at"])) == dt_util.utcnow()


async def test_last_action_in_french_uses_a_decimal_comma(hass: HomeAssistant) -> None:
    async_mock_service(hass, "fan", "turn_on")
    _start_states(hass)
    hass.states.async_set(FAN, "off")
    hass.states.async_set(TEMP, "29.5")
    entry = await _setup(hass, **{CONF_FANS: [FAN], CONF_TEMPERATURE: TEMP})
    assert "29,5 °C)" in _room(hass, entry).attributes["last_action"]


async def test_last_action_ignores_what_is_not_an_action(hass: HomeAssistant, daytime) -> None:
    """Un geste manuel ne remplace pas la dernière action de Lumina."""
    async_mock_service(hass, "homeassistant", "turn_off")
    async_mock_service(hass, "homeassistant", "turn_on")
    _start_states(hass)
    hass.states.async_set(FAN, "on")
    entry = await _setup(hass, **{CONF_FANS: [FAN]})
    assert _room(hass, entry).attributes["fans_off_delay"] == 300
    await _vacate(hass, entry, daytime, "fans_off_at")
    await _state(hass, FAN, "off")
    done = "éteint les ventilateurs, pièce vide"
    assert _room(hass, entry).attributes["last_action"] == done
    daytime.tick(timedelta(minutes=2))
    await _state(hass, LIGHT, "on")  # à la main
    await _state(hass, LIGHT, "off")
    assert _room(hass, entry).attributes["last_action"] == done
    await _state(hass, PIR, "on")
    # Le délai publié est celui qui s'appliquera, retour rapide compris
    assert _room(hass, entry).attributes["fans_off_delay"] == 600


async def test_last_action_reports_a_failure(hass: HomeAssistant) -> None:
    async def _fail(_call) -> None:
        raise HomeAssistantError("lampe muette")

    for domain in ("light", "homeassistant"):
        hass.services.async_register(domain, "turn_on", _fail)
    _start_states(hass, lux="10")
    entry = await _setup(hass)
    text = _room(hass, entry).attributes["last_action"]
    assert text.startswith("échec de ")
    assert "lampe muette" in text


async def test_last_action_survives_a_restart(hass: HomeAssistant) -> None:
    at = (dt_util.utcnow() - timedelta(hours=2)).isoformat()
    _start_states(hass, present="off")
    entry = await _setup_after_restart(
        hass, False, {"last_action": "éteint les lumières, pièce vide", "last_action_at": at}
    )
    attrs = _room(hass, entry).attributes
    assert attrs["last_action"] == "éteint les lumières, pièce vide"
    assert dt_util.parse_datetime(str(attrs["last_action_at"])) == dt_util.parse_datetime(at)


async def test_action_at_startup_wins_over_the_restored_one(hass: HomeAssistant) -> None:
    async_mock_service(hass, "light", "turn_on")
    async_mock_service(hass, "homeassistant", "turn_on")
    _start_states(hass, lux="10")
    at = (dt_util.utcnow() - timedelta(hours=2)).isoformat()
    entry = await _setup_after_restart(
        hass, True, {"last_action": "éteint les lumières, pièce vide", "last_action_at": at}
    )
    assert _room(hass, entry).attributes["last_action"].startswith("allume les lumières")


async def test_climate_delay_and_restart_time(hass: HomeAssistant, daytime) -> None:
    async_mock_service(hass, "climate", "turn_off")
    set_mode = async_mock_service(hass, "climate", "set_hvac_mode")
    _start_states(hass)
    hass.states.async_set(CLIMATE, "cool", ATTRS)
    entry = await _setup(hass, **{CONF_CLIMATES: [CLIMATE]})
    assert _room(hass, entry).attributes["climate_vacant_delay"] == 900
    assert _room(hass, entry).attributes["climate_restore_at"] is None

    await _vacate(hass, entry, daytime, "climate_vacant_at")
    stopped = dt_util.utcnow()
    await _state(hass, CLIMATE, "off", ATTRS)
    daytime.tick(timedelta(minutes=1))
    await _state(hass, PIR, "on")
    attrs = _room(hass, entry).attributes
    assert attrs["climate_vacant_delay"] == 1800
    restart = dt_util.parse_datetime(str(attrs["climate_restore_at"]))
    assert (restart - stopped).total_seconds() == pytest.approx(180, abs=1)

    # Repartie : plus rien d'annoncé, et c'est la dernière action
    daytime.tick(timedelta(minutes=2, seconds=1))
    await _later(hass)
    assert len(set_mode) == 1
    attrs = _room(hass, entry).attributes
    assert attrs["climate_restore_at"] is None
    assert attrs["last_action"] == "rétablit la clim, présence de retour"


@pytest.mark.parametrize("how", ["gone", "disabled"])
async def test_no_restart_time_when_none_will_happen(
    hass: HomeAssistant, daytime, how: str
) -> None:
    async_mock_service(hass, "climate", "turn_off")
    _start_states(hass)
    hass.states.async_set(CLIMATE, "cool", ATTRS)
    entry = await _setup(hass, **{CONF_CLIMATES: [CLIMATE]})
    await _vacate(hass, entry, daytime, "climate_vacant_at")
    await _state(hass, CLIMATE, "off", ATTRS)
    await _state(hass, PIR, "on")
    assert _room(hass, entry).attributes["climate_restore_at"] is not None
    if how == "gone":
        await _state(hass, PIR, "off")
        daytime.tick(timedelta(seconds=31))
        await _later(hass)
    else:
        await _switch(hass, entry, "auto_climate", on=False)
    assert _room(hass, entry).attributes["climate_restore_at"] is None


async def test_last_action_gives_the_felt_temperature(hass: HomeAssistant) -> None:
    """La raison ressentie porte aussi la virgule."""
    async_mock_service(hass, "fan", "turn_on")
    _start_states(hass)
    hass.states.async_set(FAN, "off")
    hass.states.async_set(TEMP, "31.5")
    hass.states.async_set(HUMIDITY, "70")
    entry = await _setup(
        hass, **{CONF_FANS: [FAN], CONF_TEMPERATURE: TEMP, CONF_HUMIDITY: HUMIDITY}
    )
    text = _room(hass, entry).attributes["last_action"]
    assert "°C ressentis" in text
    assert "." not in text


@pytest.mark.parametrize("state", ["unavailable", "22"])
async def test_sensor_silence_start_survives_a_restart(hass: HomeAssistant, state: str) -> None:
    at = (dt_util.utcnow() - timedelta(days=3)).isoformat()
    _start_states(hass, present="off")
    hass.states.async_set(TEMP, state)
    entry = await _setup_after_restart(
        hass, False, {"climate_sensor_silent_since": at}, **{CONF_TEMPERATURE: TEMP}
    )
    since = _room(hass, entry).attributes["climate_sensor_silent_since"]
    if state == "22":
        assert since is None  # il répond : la panne est finie
        return
    assert dt_util.parse_datetime(str(since)) == dt_util.parse_datetime(at)
    await _state(hass, TEMP, "22")
    assert _room(hass, entry).attributes["climate_sensor_silent_since"] is None


async def test_sensor_silence_starts_when_the_sensor_stops(hass: HomeAssistant, daytime) -> None:
    _start_states(hass, present="off")
    hass.states.async_set(TEMP, "22")
    entry = await _setup(hass, **{CONF_TEMPERATURE: TEMP})
    assert _room(hass, entry).attributes["climate_sensor_silent_since"] is None
    daytime.tick(timedelta(minutes=5))
    await _state(hass, TEMP, "unavailable")
    since = _room(hass, entry).attributes["climate_sensor_silent_since"]
    assert dt_util.parse_datetime(str(since)) == dt_util.utcnow()
