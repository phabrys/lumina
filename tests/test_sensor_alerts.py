"""Capteur de température ou d'humidité muet : signalé dans les Réparations."""

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .common import HUMIDITY, LIGHT, LUX, PIR, TEMP, _later, _setup
from custom_components.lumina.const import CONF_HUMIDITY, CONF_TEMPERATURE, DOMAIN


async def _room_with_climate_sensors(hass: HomeAssistant, temperature: str):
    hass.states.async_set(PIR, "on")
    hass.states.async_set(LUX, "500")
    hass.states.async_set(LIGHT, "off")
    hass.states.async_set(TEMP, temperature)
    hass.states.async_set(HUMIDITY, "60")
    return await _setup(hass, **{CONF_TEMPERATURE: TEMP, CONF_HUMIDITY: HUMIDITY})


def _issue(hass: HomeAssistant, entry):
    return ir.async_get(hass).async_get_issue(
        DOMAIN, f"climate_sensor_unavailable_{entry.entry_id}"
    )


@pytest.mark.parametrize("already_silent", [True, False])
async def test_silent_temperature_is_reported(hass: HomeAssistant, already_silent: bool) -> None:
    entry = await _room_with_climate_sensors(hass, "unavailable" if already_silent else "27")
    if not already_silent:
        hass.states.async_set(TEMP, "unavailable")
        await hass.async_block_till_done()
    await _later(hass, minutes=30)
    assert _issue(hass, entry) is None
    await _later(hass, hours=1, minutes=1)
    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.translation_placeholders == {"room": "Salon", "sensors": "temp salon"}

    hass.states.async_set(TEMP, "28")
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None


async def test_report_ends_after_a_reload(hass: HomeAssistant) -> None:
    entry = await _room_with_climate_sensors(hass, "unavailable")
    await _later(hass, hours=1, minutes=1)
    assert _issue(hass, entry) is not None
    hass.states.async_set(TEMP, "28")
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None


async def test_report_ends_with_the_room(hass: HomeAssistant) -> None:
    entry = await _room_with_climate_sensors(hass, "unavailable")
    await _later(hass, hours=1, minutes=1)
    assert _issue(hass, entry) is not None
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None
