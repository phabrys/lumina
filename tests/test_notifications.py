"""Entités réécrites : celles qui suivent la pièce, ou toutes si un réglage change."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .common import FAN, HUMIDITY, LIGHT, LUX, PIR, TEMP, _eid, _setup
from custom_components.lumina.const import CONF_FANS, CONF_HUMIDITY, CONF_TEMPERATURE


async def _room_with_fan(hass: HomeAssistant):
    hass.states.async_set(PIR, "on")
    hass.states.async_set(LUX, "500")
    hass.states.async_set(LIGHT, "off")
    hass.states.async_set(FAN, "off")
    hass.states.async_set(TEMP, "20")
    hass.states.async_set(HUMIDITY, "60")
    return await _setup(hass, **{CONF_FANS: [FAN], CONF_TEMPERATURE: TEMP, CONF_HUMIDITY: HUMIDITY})


def _reported(hass: HomeAssistant, entry) -> dict:
    """Instant de la dernière écriture de chaque entité de la pièce."""
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return {e.entity_id: hass.states.get(e.entity_id).last_reported for e in entities}


async def test_measure_rewrites_only_what_follows_the_room(hass: HomeAssistant, daytime) -> None:
    entry = await _room_with_fan(hass)
    before = _reported(hass, entry)
    daytime.tick(1)
    hass.states.async_set(HUMIDITY, "65")
    await hass.async_block_till_done()
    after = _reported(hass, entry)
    assert {e for e in after if after[e] != before[e]} == {
        _eid(hass, entry, "sensor", "room_state"),
        _eid(hass, entry, "sensor", "apparent_temperature"),
        _eid(hass, entry, "switch", "forced_night"),
        _eid(hass, entry, "switch", "sleeping"),
    }


async def test_setting_changed_by_the_controller_is_shown(hass: HomeAssistant) -> None:
    """Un réglage changé hors de son entité s'affiche aussitôt."""
    entry = await _room_with_fan(hass)
    room = entry.runtime_data
    room.update_setting("temperature_threshold", 31)
    room.set_enabled("fans", False)
    room.set_mode("fans", "any")
    await hass.async_block_till_done()
    assert hass.states.get(_eid(hass, entry, "number", "temperature_threshold")).state == "31"
    assert hass.states.get(_eid(hass, entry, "switch", "auto_fans")).state == "off"
    assert hass.states.get(_eid(hass, entry, "select", "fans_mode")).state == "any"
