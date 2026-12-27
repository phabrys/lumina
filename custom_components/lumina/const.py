"""Constantes de l'intégration Lumina."""

from __future__ import annotations

from datetime import time
from typing import Final

DOMAIN: Final = "lumina"

# Clés de configuration (config flow / options flow)
CONF_AREA: Final = "area_id"
CONF_PRESENCE: Final = "presence_sensors"
# Détecteurs (radar mmWave…) qui voient une personne immobile : leur absence
# est réelle, aucun dormeur caché n'est présumé
CONF_PRESENCE_STILL: Final = "presence_still_sensors"
CONF_ILLUMINANCE: Final = "illuminance_sensor"
CONF_TEMPERATURE: Final = "temperature_sensor"
CONF_LIGHTS: Final = "lights"
CONF_FANS: Final = "fans"
CONF_CLIMATES: Final = "climates"
CONF_PRESENCE_HOLD: Final = "presence_hold"
CONF_HUMIDITY: Final = "humidity_sensor"
# Entité qui met la pièce en sommeil (lit, téléphone en charge, input_boolean…)
CONF_SLEEP: Final = "sleep_entity"
# Jours travaillés (intégration Workday) et calendriers de vacances : la fin
# de nuit suit le type de chaque jour
CONF_WORKDAY: Final = "workday_entity"
CONF_HOLIDAYS: Final = "holiday_calendars"

# États d'une entité de maintien de présence considérés comme inactifs
HOLD_INACTIVE_STATES: Final = frozenset(
    {"off", "idle", "standby", "paused", "unavailable", "unknown", "not_home", "closed"}
)

# Groupes d'actionneurs
KIND_LIGHTS: Final = "lights"
KIND_FANS: Final = "fans"
KIND_CLIMATE: Final = "climate"

# Réglages exposés en entités number (restaurés au redémarrage)
SETTING_LUX_THRESHOLD: Final = "lux_threshold"
SETTING_LIGHT_OFF_DELAY: Final = "light_off_delay"
SETTING_FAN_OFF_DELAY: Final = "fan_off_delay"
SETTING_TEMP_THRESHOLD: Final = "temperature_threshold"
SETTING_OVERRIDE_DURATION: Final = "override_duration"
SETTING_DAY_BRIGHTNESS: Final = "day_brightness"
SETTING_DAY_COLOR_TEMP: Final = "day_color_temp"
SETTING_FAN_MIN_SPEED: Final = "fan_min_speed"
SETTING_FAN_SPEED_RANGE: Final = "fan_speed_range"
SETTING_LIGHT_WARNING: Final = "light_warning_duration"
SETTING_NIGHT_COLOR_TEMP: Final = "night_color_temp"
SETTING_DAYLIGHT_OFF_LUX: Final = "daylight_off_lux"
SETTING_VACANCY_CONFIRM: Final = "vacancy_confirmation"
SETTING_CLIMATE_VACANT_DELAY: Final = "climate_vacant_delay"
SETTING_FAN_MIX_SPEED: Final = "fan_mix_speed"
# Sans capteur de luminosité : marges autour du coucher et du lever du soleil
SETTING_SUNSET_ADVANCE: Final = "sunset_advance"
SETTING_SUNRISE_DELAY: Final = "sunrise_delay"

# Réglages propres à la soirée : lumières et clim, le reste suit le jour
SETTING_EVENING_BRIGHTNESS: Final = "evening_brightness"
SETTING_EVENING_COLOR_TEMP: Final = "evening_color_temp"
# Consigne de la clim allumée en soirée quand la pièce est occupée (0 = jamais)
SETTING_EVENING_CLIMATE_TEMP: Final = "evening_climate_temperature"

# Réglages propres à la nuit
SETTING_NIGHT_BRIGHTNESS: Final = "night_brightness"
SETTING_NIGHT_LIGHT_OFF_DELAY: Final = "night_light_off_delay"
SETTING_NIGHT_FAN_OFF_DELAY: Final = "night_fan_off_delay"
SETTING_NIGHT_TEMP_THRESHOLD: Final = "night_temperature_threshold"
# Veilleuse en sommeil (0 = pas d'allumage automatique)
SETTING_SLEEP_BRIGHTNESS: Final = "sleep_brightness"

DEFAULT_SETTINGS: Final[dict[str, float]] = {
    SETTING_LUX_THRESHOLD: 50,  # lx
    SETTING_LIGHT_OFF_DELAY: 120,  # s
    SETTING_FAN_OFF_DELAY: 300,  # s
    SETTING_TEMP_THRESHOLD: 27.0,  # °C
    SETTING_OVERRIDE_DURATION: 30,  # min
    SETTING_DAY_BRIGHTNESS: 100,  # %
    SETTING_EVENING_BRIGHTNESS: 70,  # %
    SETTING_NIGHT_BRIGHTNESS: 30,  # % (0 = pas d'allumage automatique la nuit)
    SETTING_NIGHT_LIGHT_OFF_DELAY: 60,  # s
    # Long par défaut : un PIR ne détecte pas un dormeur immobile.
    SETTING_NIGHT_FAN_OFF_DELAY: 1800,  # s
    SETTING_NIGHT_TEMP_THRESHOLD: 26.0,  # °C
    SETTING_SLEEP_BRIGHTNESS: 0,  # %
    # Vitesse des ventilateurs au seuil (0 = simple marche/arrêt),
    # puis montée jusqu'à 100 % sur la plage de température indiquée.
    SETTING_FAN_MIN_SPEED: 33,  # %
    SETTING_FAN_SPEED_RANGE: 3.0,  # °C
    # Baisse de la lumière avant extinction (0 = extinction directe)
    SETTING_LIGHT_WARNING: 15,  # s
    # Teinte des lumières compatibles (0 = ne pas modifier)
    SETTING_DAY_COLOR_TEMP: 4000,  # K
    SETTING_EVENING_COLOR_TEMP: 3000,  # K
    SETTING_NIGHT_COLOR_TEMP: 2700,  # K
    # Extinction quand la lumière naturelle suffit (0 = désactivé). À régler
    # au-dessus de ce que mesure le capteur avec les lampes allumées.
    SETTING_DAYLIGHT_OFF_LUX: 0,  # lx
    # Absence confirmée seulement après ce délai sans présence : évite qu'une
    # micro-coupure du détecteur vide la pièce (et lève la reprise manuelle).
    SETTING_VACANCY_CONFIRM: 30,  # s
    # Clim : délai en pièce vide avant d'appliquer l'action choisie
    SETTING_CLIMATE_VACANT_DELAY: 900,  # s
    # Ventilateurs en brassage pendant que la clim tourne
    SETTING_FAN_MIX_SPEED: 33,  # %
    # Clim allumée en froid en soirée, pièce occupée (0 = désactivé)
    SETTING_EVENING_CLIMATE_TEMP: 0,  # °C
    # Sans capteur : allumage permis avant le coucher, extinction après le
    # lever, l'intérieur étant plus sombre que dehors.
    SETTING_SUNSET_ADVANCE: 30,  # min
    SETTING_SUNRISE_DELAY: 30,  # min
}

# Ventilateurs : durée minimale entre deux bascules dues à la température
FAN_MIN_CYCLE: Final = 300  # s

# Changements d'état rapprochés d'un même groupe = une seule reprise manuelle
OVERRIDE_DEBOUNCE: Final = 5  # s

# Délai pendant lequel un appareil lent peut confirmer une commande de Lumina
# sans que la confirmation passe pour un geste manuel
CONFIRMATION_WINDOW: Final = 60  # s

# Retour peu après une extinction automatique : le délai suivant du groupe
# double, jusqu'à ce plafond (sans jamais raccourcir un délai réglé plus long).
# Une longue absence le remet à sa valeur.
QUICK_RETURN: Final[dict[str, int]] = {KIND_LIGHTS: 300, KIND_FANS: 300, KIND_CLIMATE: 600}  # s
MAX_OFF_DELAY: Final[dict[str, int]] = {KIND_LIGHTS: 900, KIND_FANS: 1800, KIND_CLIMATE: 3600}  # s
LONG_ABSENCE: Final = 1800  # s

# Soleil : remplace le capteur de luminosité absent ou muet
SUN_ENTITY: Final = "sun.sun"
SUN_BELOW_HORIZON: Final = "below_horizon"
SUN_ABOVE_HORIZON: Final = "above_horizon"
SUN_NEXT_RISING: Final = "next_rising"
SUN_NEXT_SETTING: Final = "next_setting"

# Lumière du jour : durée au-dessus du seuil avant extinction, et durée
# sous le seuil d'allumage avant de réautoriser l'allumage automatique.
DAYLIGHT_OFF_DELAY: Final = 300  # s
DAYLIGHT_RELOCK_DELAY: Final = 600  # s

# Plusieurs lumières (ou ventilateurs) : tous allumés, ou aucune action si
# l'un l'est déjà
MODE_ALL: Final = "all"
MODE_ANY: Final = "any"
MODES: Final = [MODE_ALL, MODE_ANY]

# Écart minimal de vitesse avant de réajuster un ventilateur
FAN_SPEED_MIN_CHANGE: Final = 10  # points de %

# Intervalle minimal entre deux entrées de journal de même nature
LOG_THROTTLE: Final = 600  # s

# Luminosité appliquée pendant l'avertissement avant extinction
WARNING_BRIGHTNESS: Final = 20  # %
# En dessous (sur 255), la lumière s'éteint sans avertissement
WARNING_MIN_BRIGHTNESS: Final = 3

# Plage de nuit (entités time, restaurées au redémarrage)
TIME_NIGHT_START: Final = "night_start"
# Soirée : du début de soirée au début de la nuit (même heure : pas de soirée)
TIME_EVENING_START: Final = "evening_start"
TIME_NIGHT_END: Final = "night_end"
# Fin de nuit un jour de repos (week-end, férié) ou de vacances
TIME_NIGHT_END_DAY_OFF: Final = "night_end_day_off"
TIME_NIGHT_END_HOLIDAYS: Final = "night_end_holidays"
NIGHT_END_TIMES: Final = frozenset(
    {TIME_NIGHT_END, TIME_NIGHT_END_DAY_OFF, TIME_NIGHT_END_HOLIDAYS}
)

DEFAULT_TIMES: Final[dict[str, time]] = {
    TIME_EVENING_START: time(22, 0),  # comme le début de la nuit : pas de soirée
    TIME_NIGHT_START: time(22, 0),
    TIME_NIGHT_END: time(7, 0),
    TIME_NIGHT_END_DAY_OFF: time(8, 0),
    TIME_NIGHT_END_HOLIDAYS: time(8, 0),
}

# Type d'un jour, qui choisit son heure de fin de nuit
DAY_WORK: Final = "workday"
DAY_OFF: Final = "day_off"
DAY_HOLIDAYS: Final = "holidays"
NIGHT_END_BY_DAY: Final[dict[str, str]] = {
    DAY_WORK: TIME_NIGHT_END,
    DAY_OFF: TIME_NIGHT_END_DAY_OFF,
    DAY_HOLIDAYS: TIME_NIGHT_END_HOLIDAYS,
}

PERIOD_DAY: Final = "day"
PERIOD_EVENING: Final = "evening"
PERIOD_NIGHT: Final = "night"

# Origine du sommeil : switch, entité choisie, ou lumières éteintes la nuit
SLEEP_MANUAL: Final = "manual"
SLEEP_ENTITY: Final = "entity"
SLEEP_LIGHTS_OFF: Final = "lights_off"
# Réveil à l'heure de fin de nuit, ou pièce vidée (sommeil deviné au salon) ;
# les autres réveils portent l'origine du sommeil (switch, entité)
WAKE_MORNING: Final = "morning"
WAKE_VACANT: Final = "vacant"

# Lumières éteintes à la main la nuit : simple contrôle manuel, sommeil levé
# quand la pièce se vide (salon), ou sommeil jusqu'au réveil avec la pièce
# présumée occupée (chambre)
BEDTIME_OVERRIDE: Final = "override"
BEDTIME_UNTIL_VACANT: Final = "until_vacant"
BEDTIME_UNTIL_WAKE: Final = "until_wake"
BEDTIME_MODES: Final = [BEDTIME_OVERRIDE, BEDTIME_UNTIL_VACANT, BEDTIME_UNTIL_WAKE]
SELECT_BEDTIME: Final = "bedtime_gesture"
# Switch d'avant 0.10.0 (« contrôle manuel jusqu'au matin »), repris par le select
LEGACY_NIGHT_OVERRIDE_SWITCH: Final = "night_override_until_morning"

# Entité de sommeil sans détecteur qui voit l'immobilité : elle n'endort la
# pièce que si quelqu'un y a été détecté depuis au plus ce délai
SLEEP_RECENT_PRESENCE: Final = 1800  # s

# Capteur muet depuis ce délai : signalé dans les Réparations
SENSOR_ISSUE_DELAY: Final = 3600  # s
ISSUE_PRESENCE_UNAVAILABLE: Final = "presence_unavailable"
ISSUE_CLIMATE_SENSOR_UNAVAILABLE: Final = "climate_sensor_unavailable"

# Hystérésis appliquée à la température pour éviter les bascules répétées
TEMP_HYSTERESIS: Final = 1.0

# États de la pièce (capteur enum)
ROOM_OCCUPIED: Final = "occupied"
ROOM_VACANT: Final = "vacant"
ROOM_OVERRIDE: Final = "override"
ROOM_SLEEPING: Final = "sleeping"
ROOM_STATES: Final = [ROOM_OCCUPIED, ROOM_VACANT, ROOM_OVERRIDE, ROOM_SLEEPING]

# Clim en pièce vide : action appliquée après le délai, le jour et la nuit
CLIMATE_ACTION_OFF: Final = "off"
CLIMATE_ACTION_ECO: Final = "eco"
CLIMATE_ACTION_SETBACK: Final = "setback"
CLIMATE_ACTION_NONE: Final = "none"
CLIMATE_ACTIONS: Final = [
    CLIMATE_ACTION_OFF,
    CLIMATE_ACTION_ECO,
    CLIMATE_ACTION_SETBACK,
    CLIMATE_ACTION_NONE,
]
SELECT_CLIMATE_VACANT_DAY: Final = "climate_vacant_day"
SELECT_CLIMATE_VACANT_NIGHT: Final = "climate_vacant_night"
DEFAULT_CLIMATE_ACTIONS: Final[dict[str, str]] = {
    SELECT_CLIMATE_VACANT_DAY: CLIMATE_ACTION_OFF,
    # Un détecteur peut ne pas voir un dormeur : rien la nuit par défaut.
    SELECT_CLIMATE_VACANT_NIGHT: CLIMATE_ACTION_NONE,
}

# Écart de consigne appliqué par l'action « setback »
CLIMATE_SETBACK: Final = 2.0  # °C
# Au retour dans la pièce, l'état d'avant l'action n'est rétabli que dans ce délai
CLIMATE_RESTORE_WINDOW: Final = 7200  # s
# Clim arrêtée : durée minimale avant de la relancer, pour ménager le compresseur
CLIMATE_MIN_OFF: Final = 180  # s
# Modes où la clim n'agit pas sur la température de la pièce
CLIMATE_IDLE_MODES: Final = frozenset({"off", "fan_only"})

# Ventilateurs pendant que la clim tourne
FANS_WITH_CLIMATE_NORMAL: Final = "normal"
FANS_WITH_CLIMATE_MIX: Final = "mix"
FANS_WITH_CLIMATE_OFF: Final = "off"
FANS_WITH_CLIMATE_MODES: Final = [
    FANS_WITH_CLIMATE_NORMAL,
    FANS_WITH_CLIMATE_MIX,
    FANS_WITH_CLIMATE_OFF,
]
