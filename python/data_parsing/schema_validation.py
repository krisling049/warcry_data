import json
from collections import Counter

from jsonschema import Draft201909Validator

from .constants import ABILITIES, FIGHTERS, RUNEMARKS
from .data_loading import SourceData
from .models import SCHEMAS
from .published import PUBLISHED_SUBFACTION, PUBLISHED_WARBAND
from .runemarks import FACTION, SUBFACTION, RunemarkList

SCHEMA_FILES = {
    FIGHTERS: SCHEMAS / 'source_fighter_schema.json',
    ABILITIES: SCHEMAS / 'source_ability_schema.json',
    RUNEMARKS: SCHEMAS / 'runemarks_schema.json',
}
TABLES = {
    'warband': ('PUBLISHED_WARBAND', PUBLISHED_WARBAND),
    'subfaction': ('PUBLISHED_SUBFACTION', PUBLISHED_SUBFACTION),
}


def label(entity: dict) -> str:
    return f"{entity.get('name', '?')} ({entity.get('_id', '?')})"


def validator(data_type: str) -> Draft201909Validator:
    return Draft201909Validator(json.loads(SCHEMA_FILES[data_type].read_text(encoding='utf-8')))


def validate_data(data: SourceData) -> list[str]:
    """Return every schema and duplicate-_id error in data, and the runemark errors of each schema-valid record.
    An empty list means valid."""
    errors: list[str] = []
    valid: dict[str, list[dict]] = {FIGHTERS: [], ABILITIES: []}
    for data_type, entities in ((FIGHTERS, data.fighters), (ABILITIES, data.abilities)):
        check = validator(data_type)
        for entity in entities:
            found = [f'{data_type}: {label(entity)}: {e.json_path}: {e.message}' for e in check.iter_errors(entity)]
            errors += found
            if not found:
                valid[data_type].append(entity)
    list_errors = [f'{RUNEMARKS}: {e.json_path}: {e.message}' for e in validator(RUNEMARKS).iter_errors(data.runemark_list)]
    errors += list_errors

    records = [(FIGHTERS, e) for e in data.fighters] + [(ABILITIES, e) for e in data.abilities]
    ids = [entity.get('_id') for _, entity in records]
    counts = Counter(i for i in ids if isinstance(i, str))
    errors += [f'{data_type}: {label(entity)}: duplicate _id {i}'
               for (data_type, entity), i in zip(records, ids) if isinstance(i, str) and counts[i] > 1]

    if not list_errors:
        runemark_list = RunemarkList(data.runemark_list)
        errors += [f'{RUNEMARKS}: {name} is in the list more than once' for name in runemark_list.repeated]
        for data_type, entities in valid.items():
            for entity in entities:
                errors += record_errors(data_type, entity, runemark_list)
    return errors


def record_errors(data_type: str, record: dict, runemark_list: RunemarkList) -> list[str]:
    """Every reason that a schema-valid fighter or ability cannot be published."""
    runemarks = record['runemarks']
    errors = [f'{runemark} is not in {RUNEMARKS}.json' for runemark in runemarks if runemark not in runemark_list.kinds]
    if data_type == FIGHTERS:
        factions = runemark_list.of_kind(runemarks, FACTION)
        if not factions:
            errors.append('has no faction runemark')
        alliances = sorted({runemark_list.grand_alliances[f] for f in factions})
        if len(alliances) > 1:
            errors.append(f"has faction runemarks of more than one grand alliance: {', '.join(alliances)}")
        errors += choice_errors(record['_id'], factions, 'warband')
        errors += choice_errors(record['_id'], runemark_list.of_kind(runemarks, SUBFACTION), 'subfaction')
    else:
        errors += choice_errors(record['_id'], runemark_list.of_kind(runemarks, FACTION, SUBFACTION), 'warband')
    return [f'{data_type}: {label(record)}: {error}' for error in errors]


def choice_errors(record_id: str, candidates: list[str], field: str) -> list[str]:
    name, table = TABLES[field]
    if len(candidates) > 1 and table.get(record_id) not in candidates:
        return [f"has more than one runemark for the published '{field}' ({', '.join(candidates)}): "
                f'name one in {name}']
    if len(candidates) < 2 and record_id in table:
        return [f"remove it from {name}: it has fewer than two runemarks for the published '{field}'"]
    return []
