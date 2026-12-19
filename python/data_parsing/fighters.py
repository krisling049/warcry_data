from copy import deepcopy

from .abilities import Ability
from .published import V2_FIGHTER_KEYS, ordered, publish_fighter
from .runemarks import RunemarkList


def fighter_order(published: dict) -> tuple[str, str, int]:
    return published['grand_alliance'], published['warband'], published['points']


def sort_fighters(data_to_sort: list[dict]) -> list[dict]:
    for f in data_to_sort:
        f['weapons'] = sorted(f['weapons'], key=lambda x: x['max_range'])
    return sorted(data_to_sort, key=fighter_order)


class Fighter:
    def __init__(self, source: dict, runemark_list: RunemarkList):
        self.name: str = source['name']
        self.runemarks: set[str] = set(source['runemarks'])
        self.published: dict = publish_fighter(source, runemark_list)
        self.v2: dict = ordered(source, V2_FIGHTER_KEYS)
        self.abilities: list[Ability] = []

    def __repr__(self) -> str:
        return self.name

    def as_dict(self) -> dict:
        return deepcopy(self.published)
