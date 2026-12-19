import logging
from dataclasses import dataclass
from pathlib import Path

from .constants import ABILITIES, FIGHTERS, FILE_SUFFIXES, RUNEMARKS_FILE
from .models import load_json_file

logger = logging.getLogger(__name__)


@dataclass
class SourceData:
    fighters: list[dict]
    abilities: list[dict]
    runemark_list: dict


def load_entities(file: Path) -> list[dict]:
    entities = load_json_file(file, list)
    for i, entity in enumerate(entities):
        if not isinstance(entity, dict):
            raise ValueError(f'{file}: item {i} is a JSON {type(entity).__name__}, expected an object')
    return entities


def load_all_data(src: Path) -> SourceData:
    if not src.is_dir():
        raise FileNotFoundError(f'data folder not found: {src}')
    if not (src / RUNEMARKS_FILE).is_file():
        raise FileNotFoundError(f'runemark list not found: {src / RUNEMARKS_FILE}')

    data = SourceData(fighters=[], abilities=[], runemark_list=load_json_file(src / RUNEMARKS_FILE, dict))
    # Sorted so that every export lists entities in the same order on every OS.
    for file in sorted(src.rglob('*.json'), key=lambda p: p.as_posix()):
        if file.name.endswith(FILE_SUFFIXES[FIGHTERS]):
            data.fighters.extend(load_entities(file))
        elif file.name.endswith(FILE_SUFFIXES[ABILITIES]):
            data.abilities.extend(load_entities(file))

    logger.info(f'Loaded {len(data.fighters)} fighters and {len(data.abilities)} abilities from {src}')
    return data
