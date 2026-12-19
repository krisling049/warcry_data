from .published import V2_ABILITY_KEYS, ordered, publish_ability
from .runemarks import FACTION, SUBFACTION, RunemarkList


class Ability:
    def __init__(self, source: dict, runemark_list: RunemarkList):
        self._id: str = source['_id']
        self.name: str = source['name']
        self.cost: str = source['cost']
        self.runemarks: set[str] = set(source['runemarks'])
        self.universal: bool = not runemark_list.of_kind(source['runemarks'], FACTION, SUBFACTION)
        self.published: dict = publish_ability(source, runemark_list)
        self.v2: dict = ordered(source, V2_ABILITY_KEYS)

    def __repr__(self) -> str:
        return self.name

    def tts_format(self) -> dict[str, str]:
        return {'_id': self._id}
