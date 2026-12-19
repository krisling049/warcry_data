# Warcry Data

[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Live-brightgreen)](https://krisling049.github.io/warcry_data/)
[![Data Validation](https://img.shields.io/badge/Data-Validated-blue)]()
[![Python](https://img.shields.io/badge/Python-3.10+-blue)]()

A consolidated home for data used by Warcry tools

## Table of Contents
- [Overview](#overview)
- [Data Access](#data-access)
- [Development](#development)
- [Data Structure](#data-structure)
- [Contributing](#contributing)
- [Acknowledgements](#acknowledgements)
- [Disclaimer](#disclaimer)

## Overview

This repository contains comprehensive JSON data covering all fighters and abilities in Warcry. The data is structured for programmatic access and used by various Warcry tools and applications.

### Key Features
- ✅ **Complete Data Coverage**: All Matched Play fighters, abilities and factions
- ✅ **Validated Structure**: JSON schema validation ensures data integrity  
- ✅ **Multiple Formats**: JSON, HTML, CSV, TTS-compatible exports
- ✅ **Programmatic Access**: Python tools for data manipulation
- ✅ **Live Updates**: Published via GitHub Pages

### Deviations from the Source Material
The data follows the published rules, except in the places that [DEVIATIONS.md](DEVIATIONS.md) lists.

## Data Access

### Programmatic Access
Retrieve data directly from our GitHub Pages deployment:

```bash
# All fighters data
curl https://krisling049.github.io/warcry_data/fighters.json

# All abilities data  
curl https://krisling049.github.io/warcry_data/abilities.json

# Tabletop Simulator format
curl https://krisling049.github.io/warcry_data/fighters_tts.json
```

### Available Endpoints
| Endpoint | Description | Format |
|----------|-------------|---------|
| `/fighters.json` | Complete fighter data | JSON |
| `/abilities.json` | Abilities (excluding battletraits) | JSON |
| `/battletraits.json` | Battletraits only | JSON |
| `/abilities_battletraits.json` | All abilities including battletraits | JSON |
| `/fighters_tts.json` | Tabletop Simulator format | JSON |
| `/fighters.html` | Human-readable fighter table | HTML |
| `/fighters.csv` | Fighter data for spreadsheets | CSV |
| `/v2/fighters.json` | All fighters, with all runemarks in `runemarks` | JSON |
| `/v2/abilities.json` | All abilities including battletraits, with all runemarks in `runemarks` | JSON |
| `/v2/runemarks.json` | The runemark list: faction runemarks with their Grand Alliance and subfaction runemarks, and all other runemarks | JSON |

The v2 files use the formats of the source data. A v2 fighter or ability has no `warband`, `subfaction` or
`grand_alliance`: a runemark is a faction or subfaction runemark when `v2/runemarks.json` lists it as one. An ability
applies to a fighter that has all its runemarks; an ability with no faction or subfaction runemark is universal.

## Development

### Python Tools
The repository includes Python tools for data manipulation:

```bash
# Install dependencies
pip install -r python/requirements.txt

# Report every validation error
python python/validation.py

# Validate, then write all published files to docs/ (untracked)
python python/export_data.py

# Run the tests
python -m pytest
```

### Data Structure
```
data/
├── runemarks.json   # The runemark list
├── chaos/           # Chaos Grand Alliance
├── death/           # Death Grand Alliance
├── destruction/     # Destruction Grand Alliance
├── order/           # Order Grand Alliance
└── universal/       # Universal abilities

Each warband folder contains:
├── {warband}_fighters.json    # Fighter statistics
└── {warband}_abilities.json   # Warband abilities
```

The folders are for convenience only. A fighter's faction comes from its runemarks, not from its folder.

### Runemarks

`data/runemarks.json` lists every runemark:

- **factions**: the faction runemarks. A Grand Alliance runemark, such as `order`, is also a faction runemark. Each has:
  - **name**: the runemark name
  - **grand_alliance**: the grand alliance (chaos, death, destruction, order)
  - **bladeborn**: whether the runemark is a Bladeborn runemark
  - **heroes_all**: whether the "Heroes All" rule from Questor Soulsworn applies to the faction
  - **subfactions**: the subfaction runemarks of the faction, with **name**, **bladeborn** and **heroes_all**
- **other**: all other runemarks, such as `hero`

The schema refuses any other key, at all levels.

A fighter's `runemarks` holds all its runemarks, its faction runemark included. A fighter can have more than one
faction runemark. An ability's `runemarks` holds every runemark that a fighter needs to use it. A fighter gets each
ability whose runemarks it has.

The published files keep their format. The export puts each fighter's faction runemark in `warband`, its subfaction
runemark in `subfaction` and adds its `grand_alliance`. It puts each ability's faction or subfaction runemark in
`warband`, or `universal` if it has none.

### Singleton vs Heroes All

- `singleton: true` on a fighter - A warband can include that fighter only once (e.g. each fighter of Brand's Oathbound)
- `heroes_all: true` on a faction - No limit on "hero" runemarked fighters from this warband (the limit still applies to allied heroes)
- These are independent properties that serve different gameplay mechanics

## Contributing

1. **Source of Truth**: Files in `data/` are authoritative
2. **Generated Files**: CI builds the published files from `data/` and deploys them to GitHub Pages on every merge to `main`. They are not committed.
3. **IDs**: Each new fighter or ability needs a unique `_id` of 8 lowercase letters or digits, e.g. `python -c "import uuid; print(uuid.uuid4().hex[:8])"`
4. **Validation**: Every PR runs the tests and a full validation and export
5. **Deviations**: If the data must differ from the published rules, record the difference and the reason in [DEVIATIONS.md](DEVIATIONS.md)

```bash
# Validate your changes
python python/validation.py
```

## Acknowledgements

Special thanks to these valuable contributors:

| Contributor | Projects | Links |
|-------------|----------|-------|
| **Baz** | Optimal Game State, Warcry Card Creator | [YouTube](https://www.youtube.com/@optimalgamestate) • [Card Creator](https://barrysheppard.github.io/warcry-card-creator/) • [GitHub](https://github.com/barrysheppard) |
| **Servo-Scribe** | Warcrier, Necrodamus, Mordheimer | [Warcrier](https://warcrier.net/) • [Necrodamus](https://necrodamus.org/) • [Mordheimer](https://mordheimer.net/) |
| **Hood** | Warcry Tabletop Simulator | [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3328937378) |

## Disclaimer

> **⚠️ Unofficial Fan Project**
> 
> This is an entirely unofficial fan project and is in no way associated with Games Workshop or any other company. It is a non-commercial and non-profit project developed out of love for Warcry as a game and setting.
>
> **No commercial use** • **No money requested or received** • **Personal time contribution only**
>
> For legal communication or takedown requests, please [get in touch](https://github.com/krisling049).

---

**Made with ❤️ by the Warcry community**
