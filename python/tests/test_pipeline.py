import json
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft201909Validator

from data_parsing.data_loading import load_all_data
from data_parsing.models import LOCALISATION_DATA, PROJECT_DATA, PROJECT_ROOT, SCHEMAS
from data_parsing.published import PUBLISHED_SUBFACTION, PUBLISHED_WARBAND
from data_parsing.schema_validation import validate_data
from data_parsing.warband_pipeline import WarbandDataPipeline

WARBAND = Path('order', 'twistweald')


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """A copy of the runemark list, one real warband and the universal abilities, safe to break."""
    dst = tmp_path / 'data'
    shutil.copytree(PROJECT_DATA / WARBAND, dst / WARBAND)
    shutil.copytree(PROJECT_DATA / 'universal', dst / 'universal')
    shutil.copy(PROJECT_DATA / 'runemarks.json', dst / 'runemarks.json')
    return dst


def read_list(file: Path) -> list[dict]:
    content = json.loads(file.read_text(encoding='utf-8'))
    assert isinstance(content, list)
    return content


def read_dict(file: Path) -> dict:
    content = json.loads(file.read_text(encoding='utf-8'))
    assert isinstance(content, dict)
    return content


def write(file: Path, data: list | dict) -> None:
    file.write_text(json.dumps(data, indent=4), encoding='utf-8')


def fighters_file(data_dir: Path) -> Path:
    return data_dir / WARBAND / 'twistweald_fighters.json'


def abilities_file(data_dir: Path) -> Path:
    return data_dir / WARBAND / 'twistweald_abilities.json'


def set_runemarks(data_dir: Path, *runemarks: list[str]) -> list[dict]:
    """Give the first fighters of the fixture these runemarks, and return the fighters."""
    fighters = read_list(fighters_file(data_dir))
    for fighter, marks in zip(fighters, runemarks):
        fighter['runemarks'] = marks
    write(fighters_file(data_dir), fighters)
    return fighters


def test_repo_data_is_valid() -> None:
    assert validate_data(load_all_data(PROJECT_DATA)) == []


def test_fixture_is_valid(data_dir: Path) -> None:
    assert validate_data(load_all_data(data_dir)) == []


def test_every_schema_error_is_reported(data_dir: Path) -> None:
    fighters = read_list(fighters_file(data_dir))
    del fighters[0]['points']
    del fighters[1]['points']
    write(fighters_file(data_dir), fighters)

    errors = validate_data(load_all_data(data_dir))

    assert len(errors) == 2
    assert fighters[0]['name'] in errors[0] and fighters[1]['name'] in errors[1]


@pytest.mark.parametrize('value, message', [(None, "'singleton' is a required property"),
                                            ('yes', "'yes' is not of type 'boolean'")])
def test_fighter_needs_a_boolean_singleton(data_dir: Path, value: str | None, message: str) -> None:
    fighters = read_list(fighters_file(data_dir))
    if value is None:
        del fighters[0]['singleton']
    else:
        fighters[0]['singleton'] = value
    write(fighters_file(data_dir), fighters)

    errors = validate_data(load_all_data(data_dir))

    assert len(errors) == 1 and message in errors[0]


@pytest.mark.parametrize('field', ['warband', 'subfaction', 'grand_alliance'])
def test_source_fighter_refuses_published_fields(data_dir: Path, field: str) -> None:
    fighters = read_list(fighters_file(data_dir))
    fighters[0][field] = 'order'
    write(fighters_file(data_dir), fighters)

    errors = validate_data(load_all_data(data_dir))

    assert len(errors) == 1
    assert errors[0].startswith(f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): $: '{field}' should not")


def test_duplicate_id_is_rejected(data_dir: Path) -> None:
    fighters = read_list(fighters_file(data_dir))
    fighters[1]['_id'] = fighters[0]['_id']
    write(fighters_file(data_dir), fighters)

    errors = validate_data(load_all_data(data_dir))

    assert any('duplicate _id' in e for e in errors)
    with pytest.raises(ValueError, match='duplicate _id'):
        WarbandDataPipeline(src=data_dir)


def test_id_of_a_fighter_and_an_ability_must_differ(data_dir: Path) -> None:
    fighters = read_list(fighters_file(data_dir))
    abilities = read_list(abilities_file(data_dir))
    abilities[0]['_id'] = fighters[0]['_id']
    write(abilities_file(data_dir), abilities)

    errors = validate_data(load_all_data(data_dir))

    assert [e.split(':')[0] for e in errors] == ['fighters', 'abilities']
    assert all(e.endswith(f"duplicate _id {fighters[0]['_id']}") for e in errors)


@pytest.mark.parametrize('bad_id', [['abc'], {'a': 1}])
def test_unhashable_id_is_reported_not_crashed(data_dir: Path, bad_id: object) -> None:
    fighters = read_list(fighters_file(data_dir))
    fighters[0]['_id'] = bad_id
    write(fighters_file(data_dir), fighters)

    errors = validate_data(load_all_data(data_dir))

    assert errors and all("$['_id']" in e for e in errors)


@pytest.mark.parametrize('placeholder', ['PLACEHOLDER', 'XXXXXX', 'placeholder1'])
def test_placeholder_id_is_rejected(data_dir: Path, placeholder: str) -> None:
    abilities = read_list(abilities_file(data_dir))
    abilities[0]['_id'] = placeholder
    write(abilities_file(data_dir), abilities)

    errors = validate_data(load_all_data(data_dir))

    assert errors
    assert all(e.startswith(f"abilities: {abilities[0]['name']} ({placeholder}): $['_id']: ") for e in errors)


def test_id_with_trailing_newline_is_rejected(data_dir: Path) -> None:
    fighters = read_list(fighters_file(data_dir))
    fighters[0]['_id'] += '\n'
    write(fighters_file(data_dir), fighters)

    errors = validate_data(load_all_data(data_dir))

    assert errors and all("$['_id']" in e for e in errors)


@pytest.mark.parametrize('item', [None, [], 'text'])
def test_non_object_item_is_rejected(data_dir: Path, item: object) -> None:
    fighters: list[object] = [*read_list(fighters_file(data_dir)), item]
    fighters_file(data_dir).write_text(json.dumps(fighters), encoding='utf-8')

    with pytest.raises(ValueError, match=r'twistweald_fighters\.json: item \d+ is a JSON'):
        load_all_data(data_dir)


def test_missing_runemark_list_is_reported(data_dir: Path) -> None:
    (data_dir / 'runemarks.json').unlink()

    with pytest.raises(FileNotFoundError, match='runemark list not found'):
        load_all_data(data_dir)


def test_bad_runemark_list_is_reported_not_crashed(data_dir: Path) -> None:
    runemark_list = read_dict(data_dir / 'runemarks.json')
    del runemark_list['other']
    write(data_dir / 'runemarks.json', runemark_list)

    errors = validate_data(load_all_data(data_dir))

    assert errors == ["runemarks: $: 'other' is a required property"]


@pytest.mark.parametrize('level', ['list', 'faction', 'subfaction'])
def test_runemark_list_refuses_unknown_keys(data_dir: Path, level: str) -> None:
    runemark_list = read_dict(data_dir / 'runemarks.json')
    factions = runemark_list['factions']
    i = next(i for i, f in enumerate(factions) if f['subfactions'])
    target, path = {
        'list': (runemark_list, '$'),
        'faction': (factions[0], '$.factions[0]'),
        'subfaction': (factions[i]['subfactions'][0], f'$.factions[{i}].subfactions[0]'),
    }[level]
    target['singleton'] = True
    write(data_dir / 'runemarks.json', runemark_list)

    errors = validate_data(load_all_data(data_dir))

    assert len(errors) == 1
    assert f"{path}: Additional properties are not allowed ('singleton' was unexpected)" in errors[0]


def test_runemark_must_be_in_the_list(data_dir: Path) -> None:
    fighters = set_runemarks(data_dir, ['Twistweald', 'heroe'])

    errors = validate_data(load_all_data(data_dir))

    assert errors == [f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): heroe is not in runemarks.json"]


def test_runemark_must_be_in_the_list_once(data_dir: Path) -> None:
    runemark_list = read_dict(data_dir / 'runemarks.json')
    runemark_list['other'].append('hero')
    write(data_dir / 'runemarks.json', runemark_list)

    assert validate_data(load_all_data(data_dir)) == ['runemarks: hero is in the list more than once']


def test_fighter_needs_a_faction_runemark(data_dir: Path) -> None:
    fighters = set_runemarks(data_dir, ['hero'])

    errors = validate_data(load_all_data(data_dir))

    assert errors == [f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): has no faction runemark"]


def test_grand_alliance_runemark_is_a_faction_runemark(data_dir: Path) -> None:
    fighters = set_runemarks(data_dir, ['order', 'hero'])

    published = next(f.published for f in WarbandDataPipeline(src=data_dir).fighters
                     if f.published['_id'] == fighters[0]['_id'])

    assert (published['warband'], published['grand_alliance'], published['runemarks']) == ('order', 'order', ['hero'])


def test_faction_runemarks_need_one_grand_alliance(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fighters = set_runemarks(data_dir, ['Twistweald', 'chaos'])
    monkeypatch.setitem(PUBLISHED_WARBAND, fighters[0]['_id'], 'Twistweald')

    errors = validate_data(load_all_data(data_dir))

    assert errors == [f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): "
                      'has faction runemarks of more than one grand alliance: chaos, order']


def test_second_faction_runemark_needs_a_table_entry(data_dir: Path) -> None:
    fighters = set_runemarks(data_dir, ['Twistweald', 'order'])

    errors = validate_data(load_all_data(data_dir))

    assert errors == [f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): has more than one runemark for "
                      "the published 'warband' (Twistweald, order): name one in PUBLISHED_WARBAND"]


def test_table_entry_chooses_the_published_warband(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fighters = set_runemarks(data_dir, ['Twistweald', 'hero', 'order'])
    monkeypatch.setitem(PUBLISHED_WARBAND, fighters[0]['_id'], 'order')

    published = next(f.published for f in WarbandDataPipeline(src=data_dir).fighters
                     if f.published['_id'] == fighters[0]['_id'])

    assert (published['warband'], published['runemarks']) == ('order', ['Twistweald', 'hero'])


def test_table_entry_that_is_not_needed_is_an_error(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fighters = read_list(fighters_file(data_dir))
    monkeypatch.setitem(PUBLISHED_SUBFACTION, fighters[0]['_id'], 'Twistweald')

    errors = validate_data(load_all_data(data_dir))

    assert errors == [f"fighters: {fighters[0]['name']} ({fighters[0]['_id']}): remove it from PUBLISHED_SUBFACTION: "
                      "it has fewer than two runemarks for the published 'subfaction'"]


def test_fighter_can_have_two_subfaction_runemarks(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copytree(PROJECT_DATA / 'chaos' / 'blades_of_khorne_bloodbound',
                    data_dir / 'chaos' / 'blades_of_khorne_bloodbound')
    fighters = set_runemarks(data_dir, ['Twistweald', "Garrek's Reavers", "Kamandora's Blades", 'hero'])
    assert len(validate_data(load_all_data(data_dir))) == 1
    monkeypatch.setitem(PUBLISHED_SUBFACTION, fighters[0]['_id'], "Kamandora's Blades")

    fighter = next(f for f in WarbandDataPipeline(src=data_dir).fighters if f.published['_id'] == fighters[0]['_id'])

    assert fighter.published['subfaction'] == "Kamandora's Blades"
    assert fighter.published['runemarks'] == ["Garrek's Reavers", 'hero']
    assert {r for a in fighter.abilities for r in a.runemarks} >= {"Garrek's Reavers", "Kamandora's Blades"}


def test_ability_with_two_faction_runemarks_needs_a_table_entry(data_dir: Path) -> None:
    abilities = read_list(abilities_file(data_dir))
    abilities[0]['runemarks'] = ['Twistweald', 'order']
    write(abilities_file(data_dir), abilities)

    errors = validate_data(load_all_data(data_dir))

    assert errors == [f"abilities: {abilities[0]['name']} ({abilities[0]['_id']}): has more than one runemark for "
                      "the published 'warband' (Twistweald, order): name one in PUBLISHED_WARBAND"]


def test_validation_makes_no_network_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object) -> None:
        raise AssertionError('validation opened a network connection')

    monkeypatch.setattr(socket.socket, 'connect', refuse)
    assert validate_data(load_all_data(PROJECT_DATA)) == []


def test_files_load_in_sorted_order(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copytree(PROJECT_DATA / 'order' / 'blacktalons', data_dir / 'order' / 'blacktalons')
    real_rglob = Path.rglob
    monkeypatch.setattr(Path, 'rglob', lambda self, pattern: reversed(list(real_rglob(self, pattern))))

    factions = [f['runemarks'][0] for f in load_all_data(data_dir).fighters]

    assert factions.index('Blacktalons') < factions.index('Twistweald')


def test_non_utf8_file_is_rejected(data_dir: Path) -> None:
    file = fighters_file(data_dir)
    file.write_bytes(file.read_bytes().replace(b'"name": "', b'"name": "\x92', 1))

    with pytest.raises(ValueError, match='twistweald_fighters.json'):
        load_all_data(data_dir)


def run_script(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(PROJECT_ROOT / 'python' / script), *args],
                          capture_output=True, text=True)


def test_validation_cli_uses_data_argument(data_dir: Path) -> None:
    assert run_script('validation.py', '--data', str(data_dir)).returncode == 0

    fighters = read_list(fighters_file(data_dir))
    fighters[1]['_id'] = fighters[0]['_id']
    write(fighters_file(data_dir), fighters)
    assert run_script('validation.py', '--data', str(data_dir)).returncode == 1


def test_validation_cli_rejects_missing_folder(tmp_path: Path) -> None:
    result = run_script('validation.py', '--data', str(tmp_path / 'missing'))
    assert result.returncode != 0
    assert 'data folder not found' in result.stderr


def test_export_does_not_depend_on_filesystem_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    WarbandDataPipeline().export_all(tmp_path / 'a')
    real_rglob = Path.rglob
    monkeypatch.setattr(Path, 'rglob', lambda self, pattern: reversed(list(real_rglob(self, pattern))))
    WarbandDataPipeline().export_all(tmp_path / 'b')

    files = sorted(p.relative_to(tmp_path / 'a') for p in (tmp_path / 'a').rglob('*') if p.is_file())
    assert len(files) == 12
    for file in files:
        assert (tmp_path / 'a' / file).read_bytes() == (tmp_path / 'b' / file).read_bytes(), file


def test_index_links_exactly_the_published_files(tmp_path: Path) -> None:
    (tmp_path / 'stale.json').write_text('[]', encoding='utf-8')
    WarbandDataPipeline().export_all(tmp_path)

    hrefs = re.findall(r'<a href="([^"]+)">', (tmp_path / 'index.html').read_text(encoding='utf-8'))
    written = {p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob('*') if p.is_file()}

    assert sorted(h for h in hrefs if not h.startswith('https://')) == sorted(
        written - {'index.html', 'stale.json'})


@pytest.fixture(scope='module')
def published(tmp_path_factory: pytest.TempPathFactory) -> Path:
    dst = tmp_path_factory.mktemp('docs')
    WarbandDataPipeline().export_all(dst)
    return dst


@pytest.mark.parametrize('file, schema', [('fighters.json', 'fighter_schema.json'),
                                          ('fighters_tts.json', 'fighter_schema.json'),
                                          ('abilities_battletraits.json', 'ability_schema.json'),
                                          ('v2/fighters.json', 'source_fighter_schema.json'),
                                          ('v2/abilities.json', 'source_ability_schema.json')])
def test_published_records_match_the_published_schemas(published: Path, file: str, schema: str) -> None:
    validator = Draft201909Validator(read_dict(SCHEMAS / schema))

    for record in read_list(published / file):
        assert list(validator.iter_errors(record)) == [], record['_id']


def test_published_fighter_fields(published: Path) -> None:
    fighters = {f['_id']: f for f in read_list(published / 'fighters.json')}

    assert {k: fighters['b1186552'][k] for k in ('warband', 'subfaction', 'grand_alliance', 'runemarks')} == {
        'warband': 'Stormcast Eternals Thunderstrike Stormcast', 'subfaction': '', 'grand_alliance': 'order',
        'runemarks': ['hero', 'ferocious', 'Stormcast Eternals Questor Soulsworn']}
    assert {k: fighters['d20f8ed3'][k] for k in ('warband', 'subfaction', 'grand_alliance', 'runemarks')} == {
        'warband': 'Blades of Khorne: Bloodbound', 'subfaction': "Kamandora's Blades", 'grand_alliance': 'chaos',
        'runemarks': ['hero']}


def test_published_ability_fields(published: Path) -> None:
    abilities = {a['_id']: a for a in read_list(published / 'abilities_battletraits.json')}
    universal = read_list(PROJECT_DATA / 'universal' / 'universal_abilities.json')[0]

    assert list(abilities['e40d6c52'])[:3] == ['_id', 'name', 'warband']
    assert (abilities['e40d6c52']['warband'], abilities['e40d6c52']['runemarks']) == ("Kamandora's Blades", ['hero'])
    assert (abilities[universal['_id']]['warband'], abilities[universal['_id']]['runemarks']) == (
        'universal', universal['runemarks'])


@pytest.mark.parametrize('v1_file, v2_file', [('fighters.json', 'v2/fighters.json'),
                                               ('abilities_battletraits.json', 'v2/abilities.json')])
def test_v2_has_the_records_of_v1_in_the_same_order(published: Path, v1_file: str, v2_file: str) -> None:
    assert [r['_id'] for r in read_list(published / v2_file)] == [r['_id'] for r in read_list(published / v1_file)]


def test_v2_records_are_the_source_records(published: Path) -> None:
    data = load_all_data(PROJECT_DATA)
    fighters = {f['_id']: f for f in read_list(published / 'v2' / 'fighters.json')}
    abilities = {a['_id']: a for a in read_list(published / 'v2' / 'abilities.json')}

    assert fighters == {f['_id']: f for f in data.fighters}
    assert abilities == {a['_id']: a for a in data.abilities}
    assert fighters['b1186552']['runemarks'] == ['Stormcast Eternals Thunderstrike Stormcast', 'hero', 'ferocious',
                                                 'Stormcast Eternals Questor Soulsworn']
    assert {tuple(f) for f in fighters.values()} == {('_id', 'name', 'singleton', 'movement', 'toughness', 'wounds',
                                                      'weapons', 'runemarks', 'points')}
    assert {tuple(a) for a in abilities.values()} == {('_id', 'name', 'cost', 'description', 'runemarks'),
                                                      ('_id', 'name', 'cost', 'description', 'runemarks', 'monster')}


def test_v2_runemark_list_is_the_source_list(published: Path) -> None:
    runemark_list = read_dict(published / 'v2' / 'runemarks.json')

    assert runemark_list == read_dict(PROJECT_DATA / 'runemarks.json')
    assert list(Draft201909Validator(read_dict(SCHEMAS / 'runemarks_schema.json')).iter_errors(runemark_list)) == []


def test_additional_faction_runemark_gives_abilities(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fighters = set_runemarks(data_dir, ['Twistweald', 'hero', 'Blacktalons'], ['Twistweald', 'hero'])
    monkeypatch.setitem(PUBLISHED_WARBAND, fighters[0]['_id'], 'Twistweald')
    blacktalons = data_dir / 'order' / 'blacktalons'
    shutil.copytree(PROJECT_DATA / 'order' / 'blacktalons', blacktalons)
    abilities = read_list(blacktalons / 'blacktalons_abilities.json')[:2]
    abilities[0]['runemarks'] = ['Blacktalons', 'hero']
    abilities[1]['runemarks'] = ['Blacktalons', 'priest']
    write(blacktalons / 'blacktalons_abilities.json', abilities)

    gained = {f.published['_id']: [a.name for a in f.abilities if 'Blacktalons' in a.runemarks]
              for f in WarbandDataPipeline(src=data_dir).fighters}

    assert gained[fighters[0]['_id']] == [abilities[0]['name']]
    assert gained[fighters[1]['_id']] == []


def test_tts_ability_references_resolve(published: Path) -> None:
    ability_ids = {a['_id'] for a in read_list(published / 'abilities_battletraits.json')}

    for fighter in read_list(published / 'fighters_tts.json'):
        assert {a['_id'] for a in fighter['abilities']} <= ability_ids, fighter['name']


@pytest.mark.parametrize('loc_file', sorted(LOCALISATION_DATA.glob('*.json')), ids=lambda p: p.stem)
def test_localisation_holds_only_translations(loc_file: Path) -> None:
    abilities = {a['_id']: a for a in load_all_data(PROJECT_DATA).abilities}

    for _id, fields in read_dict(loc_file).items():
        assert _id in abilities, _id
        assert fields.get('description') != abilities[_id]['description'], f'{_id} is a copy of the English text'
        for field, text in fields.items():
            assert 'â€' not in text and 'Ã' not in text, f'{_id}.{field} has mojibake'
