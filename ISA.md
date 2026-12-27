---
name: "Lumina"
task: "Projet Lumina : état idéal"
slug: lumina
phase: scoping
progress: 0/32
started: 2026-12-27T14:30:00Z
updated: 2026-12-27T14:30:00Z
---

# Lumina

> Proposition du 27 décembre 2026, tirée du dépôt. La phrase de destination (L3) est validée ; L2, L1 et les critères restent à relire.

## Ideal State

### L3 · One sentence

Chaque pièce de la maison règle seule sa lumière, sa ventilation et sa clim si justement que ses occupants oublient les interrupteurs, dorment sans être dérangés et n'écrivent jamais d'automatisation.

### L2 · Summary

Lumina donne à chaque pièce une conduite juste, qui s'efface dès que quelqu'un décide autrement.

- Les occupants trouvent la pièce prête en entrant et n'ont presque jamais à corriger.
- Les dormeurs passent la nuit sans lumière subite ni ventilateur coupé.
- Celui qui installe ajoute une pièce en quelques clics et lit dans le Journal pourquoi elle a agi.
- Celui qui maintient change une règle dans un seul module, sans surprise ailleurs.

### L1 · Full articulation

On entre, la lumière est déjà à la bonne intensité et à la bonne teinte pour l'heure. Quand il fait chaud, le ventilateur tourne à la vitesse qui convient à la température ressentie. En partant, on ne pense à rien : la lumière prévient, puis s'éteint, et la clim suit.

Un geste à la main a toujours raison. Une lampe éteinte reste éteinte tant qu'on est là ; la nuit, le geste tient jusqu'au réveil. Un dormeur immobile n'est jamais pris pour une pièce vide.

Un capteur en panne ne plonge personne dans le noir : Lumina garde l'état connu et le signale. Un redémarrage de Home Assistant ne fait rien oublier.

Ajouter une pièce se fait depuis l'interface, avec les appareils proposés d'office. Chaque décision est expliquée dans le Journal, en français ou en anglais.

Le code reflète cette répartition : une partie par domaine (lumières, ventilateurs, clim, présence, sommeil, contrôle manuel, soleil, périodes, jours), et un contrat unique pour ce qu'elles s'échangent.

## Problem

Les automatisations écrites à la main se dupliquent d'une pièce à l'autre et ne savent distinguer ni un dormeur immobile d'une pièce vide, ni un geste voulu d'un état à corriger.

## Out of Scope

- Allumer une clim en dehors de la soirée et de sa consigne.
- Remplacer les scènes, les scripts ou les automatisations générales de la maison.
- Dessiner l'interface : c'est le rôle de Lumina Card.
- Piloter une pièce sans capteur de présence.

## Language

**Contrôle manuel** : Suspension de l'automatisme d'un groupe après un geste. Dans le code : override.

**Groupe** : Les lumières, les ventilateurs ou les clims d'une pièce.

**Sommeil** : État d'une pièce où l'on dort, distinct de la nuit, qui est une plage horaire.

**Maintien de présence** : Appareil actif qui prolonge une présence sans la déclencher.

**Pièce présumée occupée** : Pièce traitée comme occupée alors que le détecteur ne voit plus le dormeur.

## Constraints

- Home Assistant seul : aucune dépendance Python supplémentaire (`requirements` vide).
- Les réglages et les entités existants survivent à une mise à jour, par migration.
- Une version neuve sur `main` se publie toute seule quand la CI réussit.
- Le dépôt est public : aucune donnée de la maison dans le code, les tests ou la documentation.

## Not yet specified

- fog: Combien de corrections par jour sont acceptables, et est-ce le même seuil dans une chambre et au salon ? — À fixer après 30 jours de relevé.
- fog: Lumina doit-il devenir un projet utilisé par d'autres foyers ? — Cela changerait la documentation et le soutien attendus.

## Test Strategy

| isc | type | check | threshold | tool | anchors_to |
|---|---|---|---|---|---|
| ISC-1 | bash | la commande réussit | 0 échec | `uv run pytest -q` | literal |
| ISC-2 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_modules.py` | literal |
| ISC-3 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_sleep.py -k "restart or restored" && uv run pytest -q tests/test_lights_off_hold.py -k "restart"` | literal |
| ISC-4 | bash | la commande réussit | code 0 | `uv run mypy && uv run ruff check custom_components tests` | literal |
| ISC-5 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "dropout or vacancy"` | literal |
| ISC-6 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "unavailable_presence or dead_presence or dying"` | literal |
| ISC-7 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "presence_hold or playing_media"` | literal |
| ISC-8 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "lights_on or color_temperature or night_dims or evening_softens"` | literal |
| ISC-9 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "lux"` | literal |
| ISC-10 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "dim_then_off or warning"` | literal |
| ISC-11 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_lights_off_delay.py` | literal |
| ISC-12 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "fan"` | literal |
| ISC-13 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "climate"` | literal |
| ISC-14 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_lights_off_hold.py` | literal |
| ISC-15 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "late or simultaneous" && uv run pytest -q tests/test_slow_devices.py` | literal |
| ISC-16 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_sleep.py -k "sleep_switch or night_light or bedtime"` | literal |
| ISC-17 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_sleep.py -k "ends or night_end" && uv run pytest -q tests/test_days.py` | literal |
| ISC-18 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_config_flow.py` | literal |
| ISC-19 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "logbook" && uv run pytest -q tests/test_messages.py` | literal |
| ISC-20 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "exposes" && uv run pytest -q tests/test_sensor.py` | literal |
| ISC-21 | manual | compter les entrées « contrôle manuel » du Journal, pièce par pièce, sur 30 jours | seuil à confirmer | manual | literal |
| ISC-22 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_sleep.py -k "climate or fan"` | literal |
| ISC-23 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_controller.py -k "disable_switch"` | literal |
| ISC-24 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_climate_restart.py` | literal |
| ISC-25 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_notifications.py` | literal |
| ISC-26 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_quick_return.py -k "learn or forget or slow"` | literal |
| ISC-27 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_quick_return.py -k "restart"` | literal |
| ISC-28 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_sensor_alerts.py` | literal |
| ISC-29 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_felt_temperature.py` | literal |
| ISC-30 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_last_action.py -k "action"` | literal |
| ISC-31 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_last_action.py -k "restart_time or not_an_action"` | literal |
| ISC-32 | bash | la commande réussit | 0 échec | `uv run pytest -q tests/test_last_action.py -k "silence"` | literal |

## Harness

None — l'intégration s'exécute dans Home Assistant ; les tests la pilotent dans une instance simulée.

## Features

### F0 · Transversal
Why: tenir les promesses communes à toutes les pièces, y compris quand la maison va mal.

- [ ] ISC-1: Toute la suite de tests passe.
- [ ] ISC-2: Une partie du contrôleur n'utilise que ses propres noms et ceux du contrat `RoomBase`.
- [ ] ISC-3: Une occupation, un geste manuel et un sommeil en cours survivent à un redémarrage.
- [ ] ISC-4: Le typage strict et le lint passent sans exception nouvelle.
- [ ] ISC-25: Une mesure de capteur ne réécrit que les entités qui suivent la pièce ; un réglage changé s'affiche aussitôt.

### F1 · Présence
Why: savoir si quelqu'un est là, même quand le capteur hésite ou se tait.

- [ ] ISC-5: Une coupure du détecteur plus courte que la confirmation n'éteint rien et ne lève pas le contrôle manuel.
- [ ] ISC-6: Un détecteur indisponible garde l'occupation en cours et ouvre une réparation.
- [ ] ISC-28: Un capteur de température ou d'humidité muet depuis une heure ouvre une réparation, refermée à son retour.
- [ ] ISC-29: Une humidité inconnue, au redémarrage par exemple, n'arrête pas des ventilateurs en marche dans une pièce occupée.
- [ ] ISC-7: Un maintien de présence prolonge une présence sans jamais la déclencher.

### F2 · Lumières
Why: avoir la bonne lumière à l'arrivée et plus rien après le départ, sans surprise.

- [ ] ISC-8: À l'arrivée, les lumières s'allument s'il fait sombre, avec l'intensité et la teinte de la période.
- [ ] ISC-9: Sans luxmètre valide, le soleil décide, marges du matin et du soir comprises.
- [ ] ISC-10: Après le départ, elles baissent puis s'éteignent ; un retour pendant la baisse rend l'intensité d'avant.
- [ ] ISC-11: Un retour rapide double le délai d'extinction suivant, dans la limite de 15 min.

### F3 · Ventilateurs et clim
Why: garder la pièce agréable quand on y est, et ne pas climatiser une pièce vide.

- [ ] ISC-12: La vitesse suit la température ressentie, avec un écart d'arrêt qui évite les bascules.
- [ ] ISC-13: En pièce vide, la clim suit le réglage choisi et retrouve son état au retour dans les 2 h.
- [ ] ISC-24: Un redémarrage pendant l'absence ne l'empêche pas de retrouver cet état, sauf si elle a été changée entre-temps.
- [ ] ISC-26: Un retour rapide double le délai suivant du groupe concerné, dans la limite de 30 min pour les ventilateurs et 1 h pour la clim ; une longue absence le remet à sa valeur.
- [ ] ISC-27: Une clim arrêtée par Lumina n'est pas relancée par elle avant 3 min.

### F4 · Contrôle manuel
Why: laisser le dernier mot à la personne présente.

- [ ] ISC-14: Une lumière éteinte à la main reste éteinte tant que la pièce est occupée.
- [ ] ISC-15: La réponse tardive d'un appareil à un ordre de Lumina n'est pas prise pour un geste.

### F5 · Nuit et sommeil
Why: laisser dormir, et se lever la nuit sans être ébloui.

- [ ] ISC-16: En sommeil, aucune lumière ne s'allume seule, sauf la veilleuse réglée.
- [ ] ISC-17: Un sommeil finit toujours, au plus tard à la fin de nuit du jour (travail, repos, vacances).

### F6 · Installation et compréhension
Why: ajouter une pièce et comprendre ses décisions sans lire le code.

- [ ] ISC-18: L'ajout d'une pièce propose d'office ses capteurs et ses appareils.
- [ ] ISC-19: Chaque décision est inscrite au Journal avec sa raison, en français et en anglais.
- [ ] ISC-30: Le capteur d'état donne la dernière action de Lumina avec sa raison et son heure, échec compris, et la garde après un redémarrage.
- [ ] ISC-31: Les délais publiés sont ceux qui s'appliqueront, retours rapides compris, et la relance différée de la clim est annoncée avec son heure.
- [ ] ISC-32: Le début d'une panne de température ou d'humidité est publié et survit à un redémarrage.
- [ ] ISC-20: Le capteur d'état publie les entités, les échéances et l'hystérésis que lit Lumina Card.

### F7 · Vie réelle
Why: mesurer le sommet visé : une maison qu'on ne corrige plus.

- [ ] ISC-21: Sur 30 jours, chaque pièce compte en moyenne moins d'un geste correctif par jour.

## Anti-criteria

- [ ] ISC-22: Anti: une pièce en sommeil n'arrête jamais un ventilateur ou une clim au seul motif qu'elle paraît vide.
- [ ] ISC-23: Anti: Lumina n'agit jamais sur un groupe dont l'automatisme est coupé.

## Decisions

- 2026-12-27 : critères tirés du README, du code et des tests existants ; aucun n'est encore ratifié.
- 2026-12-27 : la phrase L3, déduite du dépôt, a été validée ; L2 et L1 en sont le développement, encore à relire.
- 2026-12-27 : la structure en classes assemblées par `RoomController` est gardée ; des objets indépendants coûteraient cher pour un gain faible.
- 2026-12-27 : l'état des clims d'avant la pièce vide est gardé avec le capteur d'état (données de restauration, hors attributs). Une clim changée pendant le redémarrage est laissée telle quelle.

- 2026-12-27 : les retours rapides, réservés aux lumières jusque-là, s'appliquent aussi aux ventilateurs et à la clim : un historique réel montrait la moitié des arrêts annulés en quelques minutes. Chaque groupe apprend séparément.
- 2026-12-27 : la dernière action publiée reprend le texte du Journal, dans la langue de Home Assistant. Ni les gestes manuels, ni les changements de période ou de délai ne comptent comme une action.

## Remaining Work

- [ ] À examiner : La liste des états « inactifs » d'un maintien de présence existe en double, dans `const.py` et dans la carte. Elles sont identiques aujourd'hui.
- [x] Une version récente de `habluetooth` cassait les tests avec la version actuelle de Home Assistant : version fixée dans `requirements_test.txt`.

## Articulation Log

### 2026-12-27 14:26 · restate
« les deux phrases de destination me conviennent » (validation de la phrase L3 de Lumina et de celle de Lumina Card)
