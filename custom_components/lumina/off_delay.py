"""Délais d'extinction qui s'adaptent : un retour rapide allonge le suivant."""

from __future__ import annotations

from datetime import datetime

from homeassistant.util import dt as dt_util

from .base import ActuatorGroup, RoomBase
from .const import LONG_ABSENCE, MAX_OFF_DELAY, QUICK_RETURN


class OffDelayControl(RoomBase):
    """Partie du contrôleur consacrée aux délais d'extinction en pièce vide.

    Revenir juste après une extinction veut dire que personne n'était vraiment
    parti, ou que le détecteur l'a perdu. Chaque groupe (lumières,
    ventilateurs, clims) apprend séparément.
    """

    def _init_off_delay(self) -> None:
        # Début de l'absence en cours
        self._vacated_at: datetime | None = None

    def _off_delay(self, group: ActuatorGroup) -> float:
        """Délai réglé, allongé après des retours rapides, jusqu'au plafond."""
        delay = self._setting(group.off_delay_key, group.night_off_delay_key)
        return min(delay * group.off_delay_factor, max(delay, MAX_OFF_DELAY[group.kind]))

    def _note_auto_off(self, group: ActuatorGroup) -> None:
        """Groupe éteint (ou clim mise au repos) parce que la pièce est vide."""
        group.auto_off_at = dt_util.utcnow()

    def _note_vacated(self) -> None:
        """Pièce vide confirmée : l'absence commence."""
        self._vacated_at = dt_util.utcnow()

    def _note_room_return(self) -> None:
        """Retour dans la pièce : extinction trop hâtive, ou longue absence ?"""
        now = dt_util.utcnow()
        vacated_at, self._vacated_at = self._vacated_at, None
        long_absence = vacated_at is not None and (now - vacated_at).total_seconds() >= LONG_ABSENCE
        for group in self.groups.values():
            off_at, group.auto_off_at = group.auto_off_at, None
            # Le retour rapide d'abord : un délai allongé peut dépasser à lui seul
            # la durée d'une longue absence.
            if group.turning_off or (
                off_at is not None and (now - off_at).total_seconds() <= QUICK_RETURN[group.kind]
            ):
                self._lengthen_off_delay(group)
            elif long_absence and group.off_delay_factor > 1:
                group.off_delay_factor = 1
                self._log(f"{group.kind}_off_delay_reset")

    def _lengthen_off_delay(self, group: ActuatorGroup) -> None:
        """Double le délai du groupe, sauf si le plafond est déjà atteint."""
        previous = self._off_delay(group)
        group.off_delay_factor *= 2
        if self._off_delay(group) <= previous:
            group.off_delay_factor //= 2
            return
        self._log(f"{group.kind}_off_delay_longer", minutes=round(self._off_delay(group) / 60, 1))
