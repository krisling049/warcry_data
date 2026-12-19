from copy import deepcopy

from .abilities import Ability
from .published import publish_fighter
from .runemarks import RunemarkList


def sort_fighters(data_to_sort: list[dict]) -> list[dict]:
    for f in data_to_sort:
        f['weapons'] = sorted(f['weapons'], key=lambda x: x['max_range'])
    return sorted(data_to_sort, key=lambda x: (x['grand_alliance'], x['warband'], x['points']))


class Fighter:
    def __init__(self, source: dict, runemark_list: RunemarkList):
        self.name: str = source['name']
        self.runemarks: set[str] = set(source['runemarks'])
        self.published: dict = publish_fighter(source, runemark_list)
        self.abilities: list[Ability] = []

    def __repr__(self) -> str:
        return self.name

    def as_dict(self) -> dict:
        return deepcopy(self.published)
