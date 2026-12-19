import logging
from collections import defaultdict

from .abilities import Ability
from .fighters import Fighter

logger = logging.getLogger(__name__)


def assign_abilities(fighters: list[Fighter], abilities: list[Ability]) -> None:
    """Give each fighter every ability whose runemarks it has."""
    having: dict[str, list[Fighter]] = defaultdict(list)
    for fighter in fighters:
        for runemark in fighter.runemarks:
            having[runemark].append(fighter)

    assignments = 0
    for ability in abilities:
        targets = min((having.get(r, []) for r in ability.runemarks), key=len, default=fighters)
        for fighter in targets:
            if ability.runemarks <= fighter.runemarks:
                fighter.abilities.append(ability)
                assignments += 1
    logger.info(f'Assigned {assignments} abilities to fighters')
