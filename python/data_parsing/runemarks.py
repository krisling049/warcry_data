FACTION = 'faction'
SUBFACTION = 'subfaction'
OTHER = 'other'


class RunemarkList:
    """The kind of each runemark in runemarks.json, and the Grand Alliance of each faction runemark."""

    def __init__(self, data: dict) -> None:
        self.kinds: dict[str, str] = {}
        self.grand_alliances: dict[str, str] = {}
        self.repeated: list[str] = []
        for faction in data['factions']:
            self._add(faction['name'], FACTION)
            self.grand_alliances.setdefault(faction['name'], faction['grand_alliance'])
            for subfaction in faction['subfactions']:
                self._add(subfaction['name'], SUBFACTION)
        for name in data['other']:
            self._add(name, OTHER)

    def _add(self, name: str, kind: str) -> None:
        if name in self.kinds:
            self.repeated.append(name)
        else:
            self.kinds[name] = kind

    def of_kind(self, runemarks: list[str], *kinds: str) -> list[str]:
        """Each runemark of one of the kinds, once, in the order given."""
        return [r for r in dict.fromkeys(runemarks) if self.kinds.get(r) in kinds]
