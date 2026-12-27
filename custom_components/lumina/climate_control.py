"""Clims d'une pièce : action en pièce vide, rétablissement au retour, soirée."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    ATTR_HVAC_MODES,
    ATTR_MAX_TEMP,
    ATTR_MIN_TEMP,
    ATTR_PRESET_MODE,
    ATTR_PRESET_MODES,
    ATTR_TARGET_TEMP_STEP,
    PRESET_NONE,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_TEMPERATURE,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, SERVICE_TURN_OFF
from homeassistant.core import State, callback
from homeassistant.util import dt as dt_util

from .base import INVALID_STATES, ActuatorGroup, RoomBase, Timer, parse_datetime
from .const import (
    CLIMATE_ACTION_ECO,
    CLIMATE_ACTION_NONE,
    CLIMATE_ACTION_OFF,
    CLIMATE_ACTION_SETBACK,
    CLIMATE_IDLE_MODES,
    CLIMATE_MIN_OFF,
    CLIMATE_RESTORE_WINDOW,
    CLIMATE_SETBACK,
    KIND_CLIMATE,
    SELECT_CLIMATE_VACANT_DAY,
    SELECT_CLIMATE_VACANT_NIGHT,
    SETTING_EVENING_CLIMATE_TEMP,
)

_ATTR_HVAC_MODE_SAVED = "hvac_mode"
# Ce que Lumina a laissé sur la clim : mode, préréglage ou consigne selon l'action
_APPLIED = "applied"


def _running(state: State | None) -> bool:
    """La clim agit-elle sur la température (ni arrêtée, ni en simple ventilation) ?"""
    return (
        state is not None
        and state.state not in INVALID_STATES
        and state.state not in CLIMATE_IDLE_MODES
    )


def _still_applied(state: State, action: str | None, applied: Any) -> bool:
    """La clim est-elle restée comme l'action en pièce vide l'a laissée ?"""
    if action == CLIMATE_ACTION_OFF:
        return bool(state.state == applied)
    if not _running(state):
        return False
    if action == CLIMATE_ACTION_ECO:
        return bool(state.attributes.get(ATTR_PRESET_MODE) == applied)
    target = state.attributes.get(ATTR_TEMPERATURE)
    if target is None or applied is None:
        return False
    # La consigne obtenue est arrondie au cran de la clim.
    return bool(abs(target - applied) < (state.attributes.get(ATTR_TARGET_TEMP_STEP) or 0.5))


class ClimateControl(RoomBase):
    """Partie du contrôleur consacrée aux clims."""

    # Clim en pièce vide (jour / nuit)
    climate_actions: dict[str, str]

    def _init_climate(self, actions: dict[str, str]) -> None:
        self.climate_actions = actions
        # État des clims avant l'action en pièce vide, pour le rétablir au retour
        self._climate_saved: dict[str, dict[str, Any]] | None = None
        self._climate_saved_action: str | None = None
        self._climate_saved_at: datetime | None = None
        # État relu après un redémarrage, pas encore comparé aux clims
        self._climate_unverified = False
        # Retour trop proche de l'arrêt : clim relancée à cette échéance
        self._climate_restore_timer = Timer()

    def _stop_climate(self) -> None:
        self._climate_restore_timer.cancel()

    # --- Redémarrage ------------------------------------------------------

    @property
    def climate_snapshot(self) -> dict[str, Any] | None:
        """État d'avant l'action en pièce vide, à garder pour un redémarrage."""
        if self._climate_saved is None or self._climate_saved_at is None:
            return None
        return {
            "action": self._climate_saved_action,
            "at": self._climate_saved_at.isoformat(),
            "climates": self._climate_saved,
        }

    @callback
    def restore_climate_snapshot(self, stored: object) -> None:
        """Relit `climate_snapshot` ; illisible ou périmé, il est ignoré."""
        if not isinstance(stored, dict):
            return
        climates, saved_at = stored.get("climates"), parse_datetime(stored.get("at"))
        if not isinstance(climates, dict) or saved_at is None:
            return
        saved = {e: climates[e] for e in self.groups[KIND_CLIMATE].entity_ids if e in climates}
        elapsed = (dt_util.utcnow() - saved_at).total_seconds()
        if not saved or elapsed > CLIMATE_RESTORE_WINDOW:
            return
        self._climate_saved = saved
        self._climate_saved_action = stored.get("action")
        self._climate_saved_at = saved_at
        self._climate_unverified = True

    def _verify_climate_snapshot(self) -> None:
        """Oublie les clims changées pendant le redémarrage : ce choix est gardé.

        La comparaison attend que toutes les clims répondent.
        """
        if not self._climate_unverified or self._climate_saved is None:
            return
        states = {e: self.hass.states.get(e) for e in self._climate_saved}
        known = {e: s for e, s in states.items() if s and s.state not in INVALID_STATES}
        if len(known) < len(states):
            return
        self._climate_unverified = False
        action = self._climate_saved_action
        self._climate_saved = {
            e: previous
            for e, previous in self._climate_saved.items()
            if _still_applied(known[e], action, previous.get(_APPLIED))
        }
        if not self._climate_saved:
            self._clear_climate_saved()

    # --- Pièce vide et retour ---------------------------------------------

    def _climate_running(self) -> bool:
        """Une clim de la pièce agit-elle sur la température ?"""
        return any(
            _running(self.hass.states.get(entity_id))
            for entity_id in self.groups[KIND_CLIMATE].entity_ids
        )

    def _evening_climate(self) -> bool:
        """Soirée avec une consigne réglée : la clim suit la présence."""
        return (
            self.is_evening
            and not self.night_rules
            and self.settings[SETTING_EVENING_CLIMATE_TEMP] > 0
        )

    def _climate_action(self) -> str:
        """Action sur les clims en pièce vide, pour la période en cours."""
        if self._evening_climate():
            return CLIMATE_ACTION_OFF  # rallumée au retour : rien à garder en marche
        key = SELECT_CLIMATE_VACANT_NIGHT if self.night_rules else SELECT_CLIMATE_VACANT_DAY
        return self.climate_actions[key]

    def _needs_vacant_action(self, group: ActuatorGroup) -> bool:
        """Les clims n'ont d'action en pièce vide que si elle est réglée et pas encore faite."""
        if group.kind != KIND_CLIMATE:
            return True
        return (
            self._climate_action() != CLIMATE_ACTION_NONE
            and self._climate_saved is None
            and self._climate_running()
        )

    def _apply_climate_vacant(self, group: ActuatorGroup) -> None:
        """Pièce vide depuis le délai réglé : arrêt, eco ou consigne relevée."""
        action = self._climate_action()
        if action == CLIMATE_ACTION_NONE:
            return
        context = self._new_context()
        saved: dict[str, dict[str, Any]] = {}
        for entity_id in group.entity_ids:
            state = self.hass.states.get(entity_id)
            # Une clim arrêtée ou en simple ventilation n'a rien à économiser.
            if state is None or not _running(state):
                continue
            attrs = state.attributes
            previous: dict[str, Any] = {
                _ATTR_HVAC_MODE_SAVED: state.state,
                ATTR_TEMPERATURE: attrs.get(ATTR_TEMPERATURE),
                ATTR_PRESET_MODE: attrs.get(ATTR_PRESET_MODE),
            }
            if action == CLIMATE_ACTION_OFF:
                previous[_APPLIED] = HVACMode.OFF
                self._service("climate", SERVICE_TURN_OFF, [entity_id], context)
            elif action == CLIMATE_ACTION_ECO:
                if CLIMATE_ACTION_ECO not in (attrs.get(ATTR_PRESET_MODES) or []):
                    continue  # pas de mode eco sur cette clim
                previous[_APPLIED] = CLIMATE_ACTION_ECO
                self._service(
                    "climate",
                    SERVICE_SET_PRESET_MODE,
                    [entity_id],
                    context,
                    preset_mode=CLIMATE_ACTION_ECO,
                )
            elif action == CLIMATE_ACTION_SETBACK:
                target = previous[ATTR_TEMPERATURE]
                if target is None:
                    continue  # consigne double (heat_cool, auto) : pas de setback
                # Moins de froid (ou de chaud) : la consigne s'éloigne de la pièce.
                delta = -CLIMATE_SETBACK if state.state == HVACMode.HEAT else CLIMATE_SETBACK
                low = attrs.get(ATTR_MIN_TEMP, target + delta)
                high = attrs.get(ATTR_MAX_TEMP, target + delta)
                previous[_APPLIED] = min(max(target + delta, low), high)
                self._service(
                    "climate",
                    SERVICE_SET_TEMPERATURE,
                    [entity_id],
                    context,
                    temperature=previous[_APPLIED],
                )
            saved[entity_id] = previous
        if not saved:
            return
        self._climate_saved = saved
        self._climate_saved_action = action
        self._climate_saved_at = dt_util.utcnow()
        self._note_auto_off(group)
        self._log(f"climate_{action}_vacant")

    def _evaluate_climate(self) -> None:
        """Retour dans la pièce : rétablit les clims modifiées en son absence."""
        group = self.groups[KIND_CLIMATE]
        if not group.entity_ids or not self.occupied_or_presumed:
            return
        group.cancel_off_timer()
        if not self._restore_climate(group):
            self._start_evening_climate(group)

    def _restore_climate(self, group: ActuatorGroup) -> bool:
        """Rétablit l'état d'avant l'action en pièce vide ; faux si rien à rétablir."""
        saved, action, saved_at = (
            self._climate_saved,
            self._climate_saved_action,
            self._climate_saved_at,
        )
        if saved is None or saved_at is None:
            return False
        elapsed = (dt_util.utcnow() - saved_at).total_seconds()
        if self._climate_unverified and group.active and elapsed <= CLIMATE_RESTORE_WINDOW:
            return True  # une clim ne répond pas encore : rétablies à son retour
        # À une seconde près : la minuterie et l'horloge ne sont pas exactement d'accord.
        if action == CLIMATE_ACTION_OFF and group.active and elapsed < CLIMATE_MIN_OFF - 1:
            self._delay_climate_restore(CLIMATE_MIN_OFF - elapsed)
            return True
        self._clear_climate_saved()
        if not group.active or elapsed > CLIMATE_RESTORE_WINDOW:
            return False
        context = self._new_context()
        for entity_id, previous in saved.items():
            if action == CLIMATE_ACTION_OFF:
                self._service(
                    "climate",
                    SERVICE_SET_HVAC_MODE,
                    [entity_id],
                    context,
                    hvac_mode=previous[_ATTR_HVAC_MODE_SAVED],
                )
            elif action == CLIMATE_ACTION_ECO:
                self._service(
                    "climate",
                    SERVICE_SET_PRESET_MODE,
                    [entity_id],
                    context,
                    preset_mode=previous[ATTR_PRESET_MODE] or PRESET_NONE,
                )
            elif action == CLIMATE_ACTION_SETBACK and previous[ATTR_TEMPERATURE] is not None:
                self._service(
                    "climate",
                    SERVICE_SET_TEMPERATURE,
                    [entity_id],
                    context,
                    temperature=previous[ATTR_TEMPERATURE],
                )
        self._log("climate_restored")
        return True

    @property
    def climate_restore_at(self) -> datetime | None:
        """Relance de la clim annoncée ; None si personne n'est là pour en profiter."""
        return self._climate_restore_timer.at if self.occupied_or_presumed else None

    def _delay_climate_restore(self, delay: float) -> None:
        """Compresseur à peine arrêté : la clim repart un peu plus tard."""
        if self._climate_restore_timer.active:
            return

        @callback
        def _retry(_now: datetime) -> None:
            self._evaluate_climate()
            self._notify()

        self._climate_restore_timer.start(self.hass, delay, _retry)
        self._log("climate_restore_delayed", minutes=max(round(delay / 60, 1), 0.1))

    def _start_evening_climate(self, group: ActuatorGroup) -> None:
        """Soirée, pièce occupée : les clims arrêtées partent en froid à la consigne."""
        if not group.active or not self.occupied or not self._evening_climate():
            return
        wanted = self.settings[SETTING_EVENING_CLIMATE_TEMP]
        context = self._new_context()
        started = False
        for entity_id in group.entity_ids:
            state = self.hass.states.get(entity_id)
            # Seule une clim arrêtée est lancée : un autre mode a été choisi exprès.
            if state is None or state.state != HVACMode.OFF:
                continue
            attrs = state.attributes
            if HVACMode.COOL not in (attrs.get(ATTR_HVAC_MODES) or []):
                continue
            step = attrs.get(ATTR_TARGET_TEMP_STEP) or 0.5
            target = round(wanted / step) * step
            low = attrs.get(ATTR_MIN_TEMP, target)
            high = attrs.get(ATTR_MAX_TEMP, target)
            self._service(
                "climate",
                SERVICE_SET_TEMPERATURE,
                [entity_id],
                context,
                **{ATTR_HVAC_MODE: HVACMode.COOL},
                temperature=min(max(target, low), high),
            )
            started = True
        if started:
            self._log("climate_on_evening", temperature=wanted)

    def _clear_climate_saved(self) -> None:
        self._climate_restore_timer.cancel()
        self._climate_saved = None
        self._climate_saved_action = None
        self._climate_saved_at = None
        self._climate_unverified = False
