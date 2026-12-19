import json
import re
import shutil
from pathlib import Path

import pytest

from data_parsing import data_store
from data_parsing.constants import ABILITIES, FIGHTERS
from data_parsing.data_loading import load_all_data
from data_parsing.data_store import Folder
from data_parsing.models import PROJECT_DATA
from data_parsing.schema_validation import validate_data

TWISTWEALD = Path('order', 'twistweald')


@pytest.fixture
def src(tmp_path: Path) -> Path:
    dst = tmp_path / 'data'
    shutil.copytree(PROJECT_DATA / TWISTWEALD, dst / TWISTWEALD)
    shutil.copytree(PROJECT_DATA / 'universal', dst / 'universal')
    shutil.copy(PROJECT_DATA / 'runemarks.json', dst / 'runemarks.json')
    return dst


def faction(runemark_list: dict, name: str) -> dict:
    return next(f for f in runemark_list['factions'] if f['name'] == name)


def test_list_folders_finds_every_data_folder(src: Path) -> None:
    assert data_store.list_folders(src) == [Folder(src / TWISTWEALD), Folder(src / 'universal')]


def test_list_folders_skips_files_the_editor_cannot_show(src: Path) -> None:
    (src / 'x_abilities.json').write_text('[]', encoding='utf-8')
    (src / 'order' / 'other_place').mkdir()
    (src / 'order' / 'other_place' / 'bands_fighters.json').write_text('[]', encoding='utf-8')

    assert data_store.list_folders(src) == [Folder(src / TWISTWEALD), Folder(src / 'universal')]


def test_unchanged_write_keeps_every_byte(src: Path) -> None:
    for file in src.rglob('*.json'):
        original = file.read_bytes()
        data_store.write_json(file, json.loads(original))
        assert file.read_bytes() == original, file


@pytest.mark.parametrize('ending', [b'\r\n', b''])
def test_write_keeps_line_endings(tmp_path: Path, ending: bytes) -> None:
    file = tmp_path / 'x.json'
    file.write_bytes(b'[\r\n    1\r\n]' + ending)

    data_store.write_json(file, [2])

    assert file.read_bytes() == b'[\r\n    2\r\n]' + ending


def test_save_entity_replaces_in_place_and_appends(src: Path) -> None:
    file = Folder(src / TWISTWEALD).file(FIGHTERS)
    fighters = data_store.read_entities(file)

    data_store.save_entity(file, {**fighters[1], 'points': 999})
    data_store.save_entity(file, {**fighters[0], '_id': 'zzzzzzzz'})

    saved = data_store.read_entities(file)
    assert [f['_id'] for f in saved] == [f['_id'] for f in fighters] + ['zzzzzzzz']
    assert saved[1]['points'] == 999


def test_delete_entity(src: Path) -> None:
    file = Folder(src / TWISTWEALD).file(ABILITIES)
    abilities = data_store.read_entities(file)

    data_store.delete_entity(file, abilities[0]['_id'])

    assert data_store.read_entities(file) == abilities[1:]


def test_new_id_is_valid_and_unused(src: Path) -> None:
    data = load_all_data(src)
    entity_id = data_store.new_id(src)

    assert re.fullmatch(r'[0-9a-z]{8}', entity_id)
    assert entity_id not in {e['_id'] for e in data.fighters + data.abilities}


def test_schema_errors(src: Path) -> None:
    fighter = data_store.read_entities(Folder(src / TWISTWEALD).file(FIGHTERS))[0]

    assert data_store.schema_errors(FIGHTERS, fighter) == []
    assert data_store.schema_errors(FIGHTERS, {**fighter, 'points': '1'}) == ["$.points: '1' is not of type 'integer'"]


def test_create_warband_makes_valid_files(src: Path) -> None:
    folder = data_store.create_warband(src, 'chaos', 'Blades of Khorne: Test')

    assert folder.path == src / 'chaos' / 'blades_of_khorne_test'
    assert data_store.read_entities(folder.file(FIGHTERS)) == []
    assert data_store.read_entities(folder.file(ABILITIES)) == []
    assert faction(data_store.read_runemark_list(src), 'Blades of Khorne: Test') == {
        'name': 'Blades of Khorne: Test', 'grand_alliance': 'chaos', 'bladeborn': False, 'heroes_all': False,
        'subfactions': []}
    assert validate_data(load_all_data(src)) == []


@pytest.mark.parametrize('alliance, name, message', [
    ('order', 'Twistweald', 'runemark already exists: Twistweald'),
    ('death', "Kainan's Reapers", "runemark already exists: Kainan's Reapers"),
    ('order', 'hero', 'runemark already exists: hero'),
    ('elves', 'Test', 'unknown grand alliance'),
    ('order', ': !', 'no letters or digits'),
    ('order', '-', 'no letters or digits'),
])
def test_create_warband_rejects_bad_input(src: Path, alliance: str, name: str, message: str) -> None:
    before = (src / 'runemarks.json').read_bytes()

    with pytest.raises(ValueError, match=message):
        data_store.create_warband(src, alliance, name)

    assert (src / 'runemarks.json').read_bytes() == before


def test_delete_folder_keeps_the_runemark_list(src: Path) -> None:
    before = (src / 'runemarks.json').read_bytes()

    data_store.delete_folder(Folder(src / TWISTWEALD))

    assert not (src / TWISTWEALD).exists()
    assert (src / 'runemarks.json').read_bytes() == before


def test_delete_folder_deletes_only_its_record_files(src: Path) -> None:
    root = Folder(src)
    root.file(ABILITIES).write_text('[]', encoding='utf-8')
    (src / TWISTWEALD / 'notes.txt').write_text('keep', encoding='utf-8')

    data_store.delete_folder(root)
    data_store.delete_folder(Folder(src / TWISTWEALD))

    assert not root.file(ABILITIES).exists()
    assert (src / 'runemarks.json').is_file() and (src / 'universal').is_dir()
    assert [p.name for p in (src / TWISTWEALD).iterdir()] == ['notes.txt']


def test_merge_edit_keeps_unknown_keys_and_order(src: Path) -> None:
    shutil.copytree(PROJECT_DATA / 'order' / 'order', src / 'order' / 'order')
    folder = Folder(src / 'order' / 'order')
    ability = next(a for a in data_store.read_entities(folder.file(ABILITIES)) if 'monster' in a)

    entity, errors = data_store.merge_edit(src, folder, ABILITIES, ability['_id'], {'name': 'X', '_id': 'zzzzzzzz'})

    assert errors == []
    assert entity == {**ability, 'name': 'X'} and list(entity) == list(ability)


def test_merge_edit_sorts_weapon_keys(src: Path) -> None:
    folder = Folder(src / TWISTWEALD)
    fighter = data_store.read_entities(folder.file(FIGHTERS))[0]
    weapons = [dict(reversed(list(w.items()))) for w in fighter['weapons']]

    entity, _ = data_store.merge_edit(src, folder, FIGHTERS, fighter['_id'], {'weapons': weapons})

    assert [list(w) for w in entity['weapons']] == [list(w) for w in fighter['weapons']]


@pytest.mark.parametrize('runemarks, error', [
    (['hero'], 'has no faction runemark'),
    (['Twistweald', 'heroe'], 'heroe is not in runemarks.json'),
])
def test_merge_edit_checks_runemarks(src: Path, runemarks: list[str], error: str) -> None:
    folder = Folder(src / TWISTWEALD)
    fighter = data_store.read_entities(folder.file(FIGHTERS))[0]

    _, errors = data_store.merge_edit(src, folder, FIGHTERS, fighter['_id'], {'runemarks': runemarks})

    assert errors == [f"fighters: {fighter['name']} ({fighter['_id']}): {error}"]


def test_any_folder_can_hold_new_records(src: Path) -> None:
    folder = Folder(src / 'universal')
    new = data_store.new_entity(src, FIGHTERS)
    weapon = {'attacks': 3, 'dmg_crit': 3, 'dmg_hit': 1, 'max_range': 1, 'min_range': 0, 'runemark': 'axe',
              'strength': 4}

    entity, errors = data_store.merge_edit(src, folder, FIGHTERS, new['_id'],
                                           {'name': 'Test', 'runemarks': ['Twistweald'], 'weapons': [weapon]})
    data_store.save_entity(folder.file(FIGHTERS), entity)

    assert errors == []
    assert validate_data(load_all_data(src)) == []


def test_merge_runemark_list_refuses_to_remove_a_runemark_in_use(src: Path) -> None:
    runemark_list = data_store.read_runemark_list(src)
    factions = [f for f in runemark_list['factions'] if f['name'] != 'Twistweald']

    _, errors = data_store.merge_runemark_list(src, {'factions': factions})

    fighters = data_store.read_entities(Folder(src / TWISTWEALD).file(FIGHTERS))
    assert len(errors) > len(fighters)
    assert f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): Twistweald is not in runemarks.json" in errors


def test_merge_runemark_list_accepts_a_change(src: Path) -> None:
    runemark_list = data_store.read_runemark_list(src)
    faction(runemark_list, 'Twistweald')['heroes_all'] = True

    merged, errors = data_store.merge_runemark_list(src, {'factions': runemark_list['factions']})

    assert errors == []
    assert faction(merged, 'Twistweald')['heroes_all'] is True


def test_merge_edit_reports_a_blank_name_and_runemark_errors_together(src: Path) -> None:
    folder = Folder(src / TWISTWEALD)
    fighter = data_store.read_entities(folder.file(FIGHTERS))[0]

    _, errors = data_store.merge_edit(src, folder, FIGHTERS, fighter['_id'], {'name': ' ', 'runemarks': ['hero']})

    assert errors == [f"fighters:   ({fighter['_id']}): has no faction runemark", 'Name is required']


def test_duplicate_refuses_a_copy_that_is_not_valid(src: Path) -> None:
    folder = Folder(src / TWISTWEALD)
    fighters = data_store.read_entities(folder.file(FIGHTERS))
    data_store.save_entity(folder.file(FIGHTERS), {**fighters[0], 'runemarks': ['Twistweald', 'order']})
    before = folder.file(FIGHTERS).read_bytes()

    with pytest.raises(ValueError, match="name one in PUBLISHED_WARBAND"):
        data_store.duplicate_entity(src, folder, FIGHTERS, fighters[0]['_id'])

    assert folder.file(FIGHTERS).read_bytes() == before


def test_duplicate_entity_saves_a_copy(src: Path) -> None:
    file = Folder(src / TWISTWEALD).file(ABILITIES)
    original = data_store.read_entities(file)[0]

    copy = data_store.duplicate_entity(src, Folder(src / TWISTWEALD), ABILITIES, original['_id'])

    assert data_store.read_entities(file)[-1] == copy
    assert copy == {**original, '_id': copy['_id'], 'name': f"{original['name']} (copy)"}
    assert validate_data(load_all_data(src)) == []
