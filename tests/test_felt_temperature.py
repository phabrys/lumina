"""Humidité muette : la température seule sous-estime la chaleur ressentie."""

import pytest
from pytest_homeassistant_custom_component.common import async_mock_service

from homeassistant.core import HomeAssistant

from .common import FAN, HUMIDITY, LIGHT, LUX, PIR, TEMP, _setup
from custom_components.lumina.const import CONF_FANS, CONF_HUMIDITY, CONF_TEMPERATURE

pytestmark = pytest.mark.usefixtures("daytime")


async def _warm_room(hass: HomeAssistant, temperature: str, humidity: str, fan: str):
    hass.states.async_set(PIR, "on")
    hass.states.async_set(LUX, "500")
    hass.states.async_set(LIGHT, "off")
    hass.states.async_set(TEMP, temperature)
    hass.states.async_set(HUMIDITY, humidity)
    hass.states.async_set(FAN, fan)
    return await _setup(hass, **{CONF_FANS: [FAN], CONF_TEMPERATURE: TEMP, CONF_HUMIDITY: HUMIDITY})


async def test_temperature_back_before_humidity_keeps_the_fan(hass: HomeAssistant) -> None:
    """Redémarrage : la température revient quelques millisecondes avant l'humidité."""
    turn_off = async_mock_service(hass, "homeassistant", "turn_off")
    await _warm_room(hass, "unknown", "unknown", "on")
    hass.states.async_set(TEMP, "25.5")  # sous le seuil de 27 °C, ressenti au-dessus
    await hass.async_block_till_done()
    assert turn_off == []

    hass.states.async_set(TEMP, "22")
    hass.states.async_set(HUMIDITY, "50")
    await hass.async_block_till_done()
    assert len(turn_off) == 1  # vraiment frais : arrêté dès que l'humidité est connue


async def test_heat_still_starts_the_fan_without_humidity(hass: HomeAssistant) -> None:
    turn_on = async_mock_service(hass, "homeassistant", "turn_on")
    fan_on = async_mock_service(hass, "fan", "turn_on")
    await _warm_room(hass, "31", "unavailable", "off")
    assert len(turn_on) + len(fan_on) == 1
