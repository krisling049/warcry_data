# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
**Source Data:** `data/` - The source of truth
**Generated Data:** `docs/` - Built by `python/export_data.py`. Git ignores it. CI deploys it to GitHub Pages
(https://krisling049.github.io/warcry_data/). The file names in it are a public contract: third-party tools fetch them by URL.

## Development Commands
```bash
pip install -r python/requirements.txt

# Report every validation error (optionally for another data folder)
python python/validation.py [--data /path/to/data]

# Validate, then write all published files (default out: docs/)
python python/export_data.py [--data PATH] [--out PATH]

# Web editor at http://127.0.0.1:4424/: edit the runemark list, and create, edit and delete fighters and abilities
python python/data_server.py [--data PATH] [--port 4424]

# Tests
python -m pytest
```

## Architecture Overview

### Data Structure
- **Runemark list**: `data/runemarks.json` lists every runemark. A runemark is a faction runemark when it is in
  `factions`; each faction has its Grand Alliance and its subfaction runemarks. A Grand Alliance runemark (`order`) is
  also a faction runemark. All other runemarks are in `other`
- **Fighters and abilities**: `data/{grand_alliance}/{warband}/{warband}_fighters.json` and `_abilities.json`. The
  validation and the export read every `*_fighters.json` and `*_abilities.json` under `data/`, and no check or export
  uses the folders: they are only for convenience. The editor shows only `<folder>/<folder>_*.json` files
- **Runemarks of a record**: a fighter's `runemarks` holds all its runemarks, faction and subfaction runemarks included.
  An ability's `runemarks` holds every runemark a fighter needs to use it; an ability without a faction or subfaction
  runemark is universal. A fighter gets each ability whose runemarks it has
- **Schemas**: `schemas/source_{fighter|ability}_schema.json` and `schemas/runemarks_schema.json` for `data/`.
  `schemas/{fighter|ability}_schema.json` describe the published records and must not change
- **Localisation**: `localisation/{language}.json` maps ability `_id` to translated fields

### Published Fields
The export adds the fields of the published schemas: `warband` (the faction runemark), `subfaction` (the subfaction
runemark or `""`) and `grand_alliance` to fighters, and `warband` (the faction or subfaction runemark, or `universal`) to
abilities. The published `runemarks` are the others. For a record with two candidates for one field, `PUBLISHED_WARBAND`
or `PUBLISHED_SUBFACTION` in `python/data_parsing/published.py` names the one to show; validation fails without it.

### Python (`python/data_parsing/`)
- `data_loading.py` - `load_all_data` loads the runemark list and all fighter and ability files in sorted path order
- `runemarks.py` - `RunemarkList`: the kind (faction, subfaction, other) of each runemark
- `published.py` - builds the published fighters and abilities
- `schema_validation.py` - `validate_data` returns every schema error, duplicate `_id` and runemark error
- `data_processing.py` - assigns abilities to fighters with one subset test
- `warband_pipeline.py` - `WarbandDataPipeline` loads, validates (raises on any error), processes and exports
- `exporters/` - `json_exporter`, `tts_exporter`, `html_exporter` (HTML and CSV through pandas), `index_exporter`
- `data_store.py` - reads and writes source files one entity at a time for the editor: `python/data_server.py`
  (stdlib HTTP server for the page in `python/web/`). `merge_edit` puts the editable fields over the stored
  entity, so a save keeps unknown keys, key order and line endings

### Exported Formats (`docs/`)
- `fighters.json` - All fighters
- `abilities.json` - All abilities except battletraits
- `battletraits.json` - Battletraits only
- `abilities_battletraits.json` - All abilities including battletraits
- `fighters_tts.json` - Tabletop Simulator format
- `fighters.html`, `fighters.csv` - Fighter tables
- `{language}/abilities.json` - Localised abilities
- `v2/fighters.json`, `v2/abilities.json` - All fighters, and all abilities including battletraits, in the source
  formats (`schemas/source_{fighter|ability}_schema.json`): all runemarks in `runemarks`, no `warband`, `subfaction` or
  `grand_alliance`. Same record order as `fighters.json` and `abilities_battletraits.json`
- `v2/runemarks.json` - The runemark list, `data/runemarks.json`
- `index.html` - Site root, with a link to each file above

A change to a source schema or to the runemark list format is also a change to the published v2 files.

### CI
`.github/workflows/pages.yml` runs the tests and the export on every PR. On `main` it also deploys `docs/` to GitHub Pages.

## Searching the Data
```bash
# Find a fighter or ability by name
grep -rn '"name": "Bloodstoker"' data/

# All fighters that have one runemark, for example a faction runemark
jq -r --arg r Twistweald '.[] | select(.runemarks | index($r)) | .name' data/*/*/*_fighters.json

# Fighters with movement 6 or more, across all warbands
jq -r '.[] | select(.movement >= 6) | "\(.name): \(.runemarks | join(", "))"' data/*/*/*_fighters.json

# Abilities of one cost type
jq -r '.[] | select(.cost == "reaction") | "\(.runemarks): \(.name)"' data/*/*/*_abilities.json

# The faction runemarks of one Grand Alliance
jq -r '.factions[] | select(.grand_alliance == "death") | .name' data/runemarks.json
```

## Data Rules
- Fighters and Abilities require an `_id` of 8 lowercase letters or digits (e.g. the start of a uuid4), unique across
  all fighters and abilities
- Fighters require `singleton`: `true` if a warband can include the fighter only once
- Each runemark of a fighter or ability must be in `data/runemarks.json`, once
- Each fighter needs at least one faction runemark, and all its faction runemarks need the same Grand Alliance
- Grand alliances must be one of: chaos, death, destruction, order
- Schema validation is enforced - the export fails if any validation error exists
- A localisation entry holds only translated text; leave an ability out until it is translated
