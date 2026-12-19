import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft201909Validator

from .constants import ABILITIES, FIGHTERS, FILE_SUFFIXES, RUNEMARKS, RUNEMARKS_FILE
from .data_loading import SourceData, load_all_data, load_entities
from .models import load_json_file
from .runemarks import RunemarkList
from .schema_validation import SCHEMA_FILES, record_errors, validate_data

SCHEMAS = {data_type: json.loads(file.read_text(encoding='utf-8')) for data_type, file in SCHEMA_FILES.items()}
GRAND_ALLIANCES: list[str] = SCHEMAS[RUNEMARKS]['properties']['factions']['items']['properties']['grand_alliance']['enum']
ABILITY_COSTS: list[str] = SCHEMAS[ABILITIES]['properties']['cost']['enum']


@dataclass(frozen=True)
class Folder:
    """A folder of fighter and ability files. Where a record is stored has no effect on the data."""
    path: Path

    def file(self, data_type: str) -> Path:
        return self.path / f'{self.path.name}{FILE_SUFFIXES[data_type]}'


def list_folders(src: Path) -> list[Folder]:
    """Each folder with a fighters or abilities file named after the folder, the files that the editor shows."""
    paths = {f.parent for f in src.rglob('*.json') if f.name.endswith(tuple(FILE_SUFFIXES.values()))}
    folders = [Folder(path) for path in sorted(paths, key=lambda p: p.as_posix())]
    return [f for f in folders if any(f.file(data_type).is_file() for data_type in FILE_SUFFIXES)]


def folder_slug(name: str) -> str:
    return re.sub(r'[^a-z0-9-]+', '_', name.lower()).strip('_')


def read_entities(file: Path) -> list[dict]:
    return load_entities(file) if file.is_file() else []


def read_runemark_list(src: Path) -> dict:
    return load_json_file(src / RUNEMARKS_FILE, dict)


def write_json(file: Path, data: list | dict) -> None:
    """Write data in the source format and keep the file's line endings, so a save without changes is a no-op."""
    raw = file.read_bytes() if file.is_file() else b'\n'
    eol = '\r\n' if b'\r\n' in raw else '\n'
    text = json.dumps(data, indent=4, ensure_ascii=False) + ('\n' if raw.endswith(b'\n') else '')
    file.write_bytes(text.replace('\n', eol).encode('utf-8'))


def used_ids(src: Path) -> set[str]:
    data = load_all_data(src)
    return {e.get('_id', '') for e in data.fighters + data.abilities}


def new_id(src: Path) -> str:
    taken = used_ids(src)
    while (candidate := uuid.uuid4().hex[:8]) in taken:
        pass
    return candidate


def template(data_type: str, entity_id: str) -> dict:
    if data_type == FIGHTERS:
        return {'_id': entity_id, 'name': '', 'singleton': False, 'movement': 0, 'toughness': 0, 'wounds': 0,
                'weapons': [], 'runemarks': [], 'points': 0}
    return {'_id': entity_id, 'name': '', 'cost': 'double', 'description': '', 'runemarks': []}


def new_entity(src: Path, data_type: str) -> dict:
    """An unsaved entity with a free _id."""
    return template(data_type, new_id(src))


def find_entity(folder: Folder, data_type: str, entity_id: str) -> dict:
    """The stored entity, or an empty dict if there is none."""
    return next((e for e in read_entities(folder.file(data_type)) if e.get('_id') == entity_id), {})


def merge_edit(src: Path, folder: Folder, data_type: str, entity_id: str, edited: dict) -> tuple[dict, list[str]]:
    """Put the editable fields of edited over the stored entity. Return the result and every reason not to save it."""
    original = find_entity(folder, data_type, entity_id)
    if not original:
        if entity_id in used_ids(src):
            return {}, [f'_id {entity_id} is used by another entity']
        original = template(data_type, entity_id)

    entity = {**original, **{k: v for k, v in edited.items() if k != '_id'}}
    if data_type == FIGHTERS and isinstance(entity.get('weapons'), list):
        entity['weapons'] = [dict(sorted(w.items())) if isinstance(w, dict) else w for w in entity['weapons']]
    errors = schema_errors(data_type, entity)
    if not errors:
        errors = record_errors(data_type, entity, RunemarkList(read_runemark_list(src)))
    if not str(entity.get('name', '')).strip():
        errors.append('Name is required')
    return entity, errors


def merge_runemark_list(src: Path, edited: dict) -> tuple[dict, list[str]]:
    """Put edited over the runemark list. Return the result and each error that it adds to the data."""
    data = load_all_data(src)
    runemark_list = {**data.runemark_list, **edited}
    errors = schema_errors(RUNEMARKS, runemark_list)
    if not errors:
        before = set(validate_data(data))
        errors = [e for e in validate_data(SourceData(data.fighters, data.abilities, runemark_list)) if e not in before]
    return runemark_list, errors


def write_runemark_list(src: Path, runemark_list: dict) -> None:
    write_json(src / RUNEMARKS_FILE, runemark_list)


def duplicate_entity(src: Path, folder: Folder, data_type: str, entity_id: str) -> dict:
    """Save a copy of the entity with a new _id and return it."""
    original = find_entity(folder, data_type, entity_id)
    if not original:
        raise ValueError(f'no {data_type} with _id {entity_id} in {folder.path.name}')
    copy = {**original, '_id': new_id(src), 'name': f"{original.get('name', '')} (copy)"}
    errors = schema_errors(data_type, copy) or record_errors(data_type, copy, RunemarkList(read_runemark_list(src)))
    if errors:
        raise ValueError('the copy is not valid: ' + '\n'.join(errors))
    save_entity(folder.file(data_type), copy)
    return copy


def schema_errors(data_type: str, entity: dict) -> list[str]:
    validator = Draft201909Validator(SCHEMAS[data_type])
    return [f'{error.json_path}: {error.message}' for error in validator.iter_errors(entity)]


def save_entity(file: Path, entity: dict) -> None:
    """Replace the entity with the same _id in file, or append it."""
    entities = read_entities(file)
    index = next((i for i, e in enumerate(entities) if e.get('_id') == entity['_id']), len(entities))
    entities[index:index + 1] = [entity]
    write_json(file, entities)


def delete_entity(file: Path, entity_id: str) -> None:
    write_json(file, [e for e in read_entities(file) if e.get('_id') != entity_id])


def create_warband(src: Path, grand_alliance: str, name: str) -> Folder:
    """Add a faction runemark to the list, and a folder with empty fighters and abilities files for its records."""
    if grand_alliance not in GRAND_ALLIANCES:
        raise ValueError(f'unknown grand alliance: {grand_alliance}')
    slug = folder_slug(name)
    if not re.search('[a-z0-9]', slug):
        raise ValueError(f'warband name has no letters or digits: {name!r}')
    runemark_list = read_runemark_list(src)
    if name in RunemarkList(runemark_list).kinds:
        raise ValueError(f'runemark already exists: {name}')

    folder = Folder(src / grand_alliance / slug)
    if folder.path.exists():
        raise ValueError(f'folder already exists: {folder.path}')
    folder.path.mkdir(parents=True)
    write_json(folder.file(FIGHTERS), [])
    write_json(folder.file(ABILITIES), [])
    runemark_list['factions'].append(
        {'name': name, 'grand_alliance': grand_alliance, 'bladeborn': False, 'heroes_all': False, 'subfactions': []})
    write_runemark_list(src, runemark_list)
    return folder


def delete_folder(folder: Folder) -> None:
    """Delete the fighters and abilities files of the folder, then the folder if nothing else is in it."""
    for data_type in FILE_SUFFIXES:
        folder.file(data_type).unlink(missing_ok=True)
    if not any(folder.path.iterdir()):
        folder.path.rmdir()
