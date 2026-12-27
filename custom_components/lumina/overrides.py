"""Contrôle manuel d'une pièce : reprise d'un groupe à la main, maintien et fin."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.climate import ATTR_FAN_MODE, ATTR_PRESET_MODE
from homeassistant.components.fan import ATTR_PERCENTAGE
from homeassistant.const import ATTR_TEMPERATURE, STATE_OFF
from homeassistant.core import State, callback
from homeassistant.util import dt as dt_util

from .base import STATE_FIELD, ActuatorGroup, RoomBase
from .const import (
    BEDTIME_OVERRIDE,
    KIND_CLIMATE,
    KIND_FANS,
    KIND_LIGHTS,
    OVERRIDE_DEBOUNCE,
    SETTING_OVERRIDE_DURATION,
)

# Attributs dont un changement manuel vaut reprise, en plus de l'état
_OVERRIDE_ATTRIBUTES: dict[str, tuple[str, ...]] = {
    KIND_FANS: (ATTR_PERCENTAGE,),
    KIND_CLIMATE: (ATTR_TEMPERATURE, ATTR_PRESET_MODE, ATTR_FAN_MODE),
}


def changed_fields(group: ActuatorGroup, old_state: State, new_state: State) -> dict[str, Any]:
    """État et réglages (vitesse, consigne…) qui ont changé sur un appareil du groupe."""
    changed: dict[str, Any] = {}
    if old_state.state != new_state.state:
        changed[STATE_FIELD] = new_state.state
    for attr in _OVERRIDE_ATTRIBUTES.get(group.kind, ()):
        value = new_state.attributes.get(attr)
        if old_state.attributes.get(attr) != value:
            changed[attr] = value
    return changed


class OverrideControl(RoomBase):
    """Partie du contrôleur consacrée au contrôle manuel.

    Un geste sur un appareil suspend l'automatisme de son groupe : pendant la
    durée réglée, jusqu'au réveil en sommeil, ou tant que la pièce reste
    occupée pour des lumières éteintes à la main.
    """

    @callback
    def restore_override(
        self, kind: str, until: datetime, *, until_wake: bool, until_vacant: bool = False
    ) -> None:
        """Contrôle manuel d'avant le redémarrage : repris jusqu'à son échéance."""
        group = self.groups[kind]
        if not group.entity_ids:
            return
        if until <= dt_util.utcnow():
            if not until_vacant:
                return
            until = self._next_night_end()  # cette limite n'est pas une fin
        group.override_until_wake = until_wake
        group.override_until_vacant = until_vacant
        self._arm_override(group, until)

    def _arm_override(self, group: ActuatorGroup, until: datetime) -> None:
        """Programme la fin de la reprise manuelle du groupe."""

        @callback
        def _end_override(_now: datetime) -> None:
            if group.override_until_wake and self._wake_if_due():
                return  # le réveil a levé ce geste avec les autres
            if group.override_until_vacant and self.occupied and not self._any_on(group):
                # Pas d'échéance pour ce geste : seule une limite pour la minuterie.
                self._arm_override(group, self._next_night_end())
                return
            group.clear_override()
            self._log(f"{group.kind}_override_end")
            self.async_reevaluate()

        group.override_timer.start_at(self.hass, until, _end_override)
        self._notify()

    def _start_override(self, group: ActuatorGroup, *, turned_on: bool = False) -> None:
        minutes = self.settings[SETTING_OVERRIDE_DURATION]
        if not group.entity_ids or not group.enabled or minutes <= 0:
            return
        if group.override_until_vacant and not self._any_on(group):
            return  # toujours éteintes : le geste tient
        now = self.hass.loop.time()
        if (
            group.overridden
            and group.override_started is not None
            and now - group.override_started < OVERRIDE_DEBOUNCE
            and not group.override_until_vacant  # rallumées aussitôt : nouveau geste
        ):
            # Même geste (extinction + changement de vitesse, plusieurs lampes…)
            return
        group.clear_override()
        group.cancel_pending()
        if group.kind == KIND_CLIMATE:
            self._clear_climate_saved()  # la clim est reprise en main
        if group.kind == KIND_LIGHTS:
            self._release_wake_hold()  # geste sur la lumière : on est réveillé
            if self.sleeping and not turned_on and not self.night_light_lit:
                # Le sommeil la garde déjà éteinte. Seule une veilleuse éteinte
                # à la main est un refus tenu jusqu'au réveil.
                return
        group.override_started = now
        group.override_turned_on = turned_on
        if self.sleeping and self.sleeping_until is not None and not turned_on:
            # En sommeil, un geste tient jusqu'au réveil. Un allumage à la main
            # garde la durée réglée, pour ne pas laisser une lumière allumée
            # toute la nuit dans une pièce vide.
            group.override_until_wake = True
            until = self.sleeping_until
            self._log(
                f"{group.kind}_override_wake",
                time=dt_util.as_local(until).strftime("%H:%M"),
            )
        else:
            until = dt_util.utcnow() + timedelta(minutes=minutes)
            self._log_override_later(group, minutes)
        self._arm_override(group, until)

    def _hold_lights_off(self, group: ActuatorGroup, changed: dict[str, Any]) -> None:
        """Lumières éteintes à la main dans une pièce occupée : elles le restent.

        Le geste tient jusqu'au départ, pour ne pas rallumer sur des personnes
        qui ont éteint et sont restées. En sommeil, le sommeil les garde déjà
        éteintes. La nuit, le réglage « Durée réglée » garde sa durée.
        """
        if (
            group.kind != KIND_LIGHTS
            or not group.overridden
            or group.override_until_vacant
            or changed.get(STATE_FIELD) != STATE_OFF
            or self._any_on(group)
            or not self.occupied
            or self.sleeping
            or (self.is_night and self.bedtime_gesture == BEDTIME_OVERRIDE)
        ):
            return
        group.override_until_vacant = True
        group.override_turned_on = False
        self._log("lights_override_vacant")
        self._arm_override(group, self._next_night_end())

    def _log_override_later(self, group: ActuatorGroup, minutes: float) -> None:
        """Journal du contrôle manuel, une fois le geste terminé.

        Deux lampes éteintes au coucher font passer en sommeil à la seconde :
        le contrôle « pendant 30 min » de la première n'est alors pas annoncé.
        """
        started = group.override_started

        @callback
        def _log_override(_now: datetime) -> None:
            if (
                group.override_started == started
                and not group.override_until_wake
                and not group.override_until_vacant
            ):
                self._log(f"{group.kind}_override", minutes=minutes)

        group.override_log_timer.start(self.hass, OVERRIDE_DEBOUNCE, _log_override)
