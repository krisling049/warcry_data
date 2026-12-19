# Warcry Data Python Tools

Validates the source data in `data/` and builds the published files.

## Setup

Python 3.10 or later.

```bash
python -m venv .venv
.venv/Scripts/pip install -r python/requirements.txt   # Windows
.venv/bin/pip install -r python/requirements.txt       # macOS/Linux
```

Run all commands from the repository root.

## Scripts

| Command | Purpose |
|---------|---------|
| `python python/validation.py [--data PATH]` | Report every schema error, duplicate `_id` and runemark error. Exits 1 if any exist. |
| `python python/export_data.py [--data PATH] [--out PATH]` | Validate, then write all published files (default `docs/`, which git ignores). |
| `python python/data_server.py [--data PATH] [--port 4424]` | Serve the editor at `http://127.0.0.1:4424/`. Edit the runemark list, and create, edit and delete fighters and abilities. |
| `python -m pytest` | Run the tests. |

## Editor

The editor is a web page in `web/`, served by `data_server.py`. It reads and writes files through
`data_parsing/data_store.py`. Select an item in the tree on the left, then edit it in the form on the right.

- **Save** (Ctrl+S) checks the item against its schema and the runemark list, then writes its file. A save keeps
  unknown keys, key order and line endings.
- **Runemark list** (at the top of the tree) edits `data/runemarks.json`: the faction runemarks, the subfaction
  runemarks with their faction, and the other runemarks. A save is refused if it gives any fighter or ability a
  runemark error, for example when it removes a runemark that a fighter has.
- A fighter's or ability's **Runemarks** field holds all its runemarks, its faction and subfaction runemarks included.
- **New fighter** and **New ability** add to the selected folder. New items get a unique `_id`. The folder has no effect
  on the data.
- **Duplicate** saves a copy of the selected fighter or ability with a new `_id`. It refuses a copy that is not valid.
- **New warband** adds a faction runemark to the runemark list, and makes a folder with empty fighters and abilities
  files.
- **Delete folder** deletes the folder's fighters and abilities files, then the folder if it is empty. The runemark
  list does not change.
- **Validate all** runs the same checks as `validation.py`.

The editor shows the files `<folder>/<folder>_fighters.json` and `<folder>/<folder>_abilities.json`. Other fighter and
ability files are valid data, but the editor does not show them.

A fighter with two faction runemarks, or two subfaction runemarks, needs an entry in `PUBLISHED_WARBAND` or
`PUBLISHED_SUBFACTION` in `data_parsing/published.py` before it can be saved; an ability with two faction or
subfaction runemarks needs one in `PUBLISHED_WARBAND`. The server reads these tables when it starts: restart it
after you change them.

A save writes the whole file in the standard format (4-space indent), so a file with other spacing changes on its
first save. Use one tab per data folder: the last save wins, and a save from a stale tab adds back an item that
was deleted in another tab.

The filter box matches a folder, fighter or ability name, or a runemark. The URL of each item
(`#<folder>/<type>/<_id>`, or `#runemarks`) opens that item. The server listens on 127.0.0.1 only. It refuses requests with an unknown `Host` header, and changes that
are not sent as `application/json`, so other web pages cannot change your data.

## Pipeline

- `data_loading.py` - loads `runemarks.json` and every `*_fighters.json` and `*_abilities.json` in sorted path order.
- `schema_validation.py` - validates each entity against `schemas/`, checks that `_id`s are unique, and checks the
  runemarks of each fighter and ability against the runemark list.
- `published.py` - makes the published fighters and abilities: it puts the faction and subfaction runemarks in
  `warband` and `subfaction`, and adds `grand_alliance`.
- `data_processing.py` - gives each fighter every ability whose runemarks it has.
- `warband_pipeline.py` - runs the steps above and writes all outputs.
- `exporters/` - JSON, Tabletop Simulator, HTML and CSV writers.

## Outputs

`abilities.json`, `battletraits.json`, `abilities_battletraits.json`, `fighters.json`, `fighters_tts.json`,
`fighters.html`, `fighters.csv`, `<language>/abilities.json` for each file in `localisation/`, `v2/fighters.json`,
`v2/abilities.json` and `v2/runemarks.json` (the source formats), and `index.html`, which links to each of the other
files.

A localisation file maps an ability `_id` to its translated fields. Leave an ability out until it is translated;
the export then uses the English text.
