from .constants import UNIVERSAL
from .runemarks import FACTION, SUBFACTION, RunemarkList

# A published 'warband' or 'subfaction' holds one name. For a record with more than one candidate runemark, these
# tables name the one that the field shows. The other candidates stay in the published 'runemarks'.
PUBLISHED_WARBAND = {
    'b1186552': 'Stormcast Eternals Thunderstrike Stormcast',
}
PUBLISHED_SUBFACTION: dict[str, str] = {}

FIGHTER_KEYS = ('_id', 'name', 'warband', 'subfaction', 'singleton', 'grand_alliance', 'movement', 'toughness',
                'wounds', 'weapons', 'runemarks', 'points')
V2_FIGHTER_KEYS = ('_id', 'name', 'singleton', 'movement', 'toughness', 'wounds', 'weapons', 'runemarks', 'points')
V2_ABILITY_KEYS = ('_id', 'name', 'cost', 'description', 'runemarks')


def ordered(record: dict, keys: tuple[str, ...]) -> dict:
    """The record with these keys first, in this order, then its other keys in their order."""
    return {key: record[key] for key in keys} | {key: value for key, value in record.items() if key not in keys}


def shown(record_id: str, candidates: list[str], table: dict[str, str]) -> str:
    """The candidate that a published field with room for one name shows, or '' if there are none."""
    if len(candidates) > 1:
        return table[record_id]
    return candidates[0] if candidates else ''


def publish_fighter(fighter: dict, runemark_list: RunemarkList) -> dict:
    """The fighter in the format of fighter_schema.json."""
    runemarks = fighter['runemarks']
    warband = shown(fighter['_id'], runemark_list.of_kind(runemarks, FACTION), PUBLISHED_WARBAND)
    subfaction = shown(fighter['_id'], runemark_list.of_kind(runemarks, SUBFACTION), PUBLISHED_SUBFACTION)
    derived = {
        'warband': warband,
        'subfaction': subfaction,
        'grand_alliance': runemark_list.grand_alliances[warband],
        'runemarks': [r for r in runemarks if r not in (warband, subfaction)],
    }
    return ordered(fighter | derived, FIGHTER_KEYS)


def publish_ability(ability: dict, runemark_list: RunemarkList) -> dict:
    """The ability in the format of ability_schema.json, with 'warband' after 'name'."""
    groups = runemark_list.of_kind(ability['runemarks'], FACTION, SUBFACTION)
    warband = shown(ability['_id'], groups, PUBLISHED_WARBAND) or UNIVERSAL
    published: dict = {}
    for key, value in ability.items():
        published[key] = [r for r in value if r != warband] if key == 'runemarks' else value
        if key == 'name':
            published['warband'] = warband
    return published
