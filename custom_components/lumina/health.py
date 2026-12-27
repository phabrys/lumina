"""Capteurs muets : panne signalée dans les Réparations de Home Assistant."""

from __future__ import annotations

from datetime import datetime

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util

from .base import INVALID_STATES, Timer
from .const import DOMAIN, SENSOR_ISSUE_DELAY


def silent_entities(hass: HomeAssistant, entity_ids: list[str]) -> list[str]:
    """Entités sans état exploitable."""
    return [
        entity_id
        for entity_id in entity_ids
        if (state := hass.states.get(entity_id)) is None or state.state in INVALID_STATES
    ]


class SilenceAlert:
    """Signale des capteurs d'une pièce muets depuis plus d'une heure."""

    def __init__(
        self, hass: HomeAssistant, issue: str, suffix: str, room: str, entity_ids: list[str]
    ) -> None:
        self._hass = hass
        self._issue = issue
        self._issue_id = f"{issue}_{suffix}"
        self._room = room
        self._entity_ids = entity_ids
        self._timer = Timer()
        self._raised = False
        # Début de la panne en cours, None quand tous répondent
        self.since: datetime | None = None

    @callback
    def check(self) -> None:
        """À appeler au démarrage et à chaque changement d'un des capteurs."""
        if not silent_entities(self._hass, self._entity_ids):
            self._timer.cancel()
            # Sans condition : la panne a pu être signalée avant un rechargement.
            ir.async_delete_issue(self._hass, DOMAIN, self._issue_id)
            self._raised = False
            self.since = None
            return
        if self.since is None:
            self.since = dt_util.utcnow()
        if not self._raised and not self._timer.active:
            self._timer.start(self._hass, SENSOR_ISSUE_DELAY, self._raise)

    @callback
    def restore_since(self, since: datetime) -> None:
        """Panne commencée avant le redémarrage, si elle dure encore."""
        if silent_entities(self._hass, self._entity_ids):
            self.since = min(self.since or since, since)

    @callback
    def cancel(self) -> None:
        self._timer.cancel()

    @callback
    def _raise(self, _now: datetime) -> None:
        silent = silent_entities(self._hass, self._entity_ids)
        if not silent:
            return
        names = [
            state.name if (state := self._hass.states.get(entity_id)) is not None else entity_id
            for entity_id in silent
        ]
        ir.async_create_issue(
            self._hass,
            DOMAIN,
            self._issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=self._issue,
            translation_placeholders={"room": self._room, "sensors": ", ".join(names)},
        )
        self._raised = True
