"""The configuration directory, and loading the files in it.

DOOZ_CONFIG names a directory with the server's configuration files:

    $DOOZ_CONFIG/
        workflows/      one YAML or JSON file per workflow
        issuetypes/     one YAML or JSON file per issue type

Without DOOZ_CONFIG, ./config is used if it exists. A file's name without the
extension is its id.
"""

import json
import os
import re
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

DEFAULT_CONFIG_DIR = Path("config")
EXTENSIONS = {".yaml", ".yml", ".json"}
ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


class ConfigError(Exception):
    """Configuration that can't be loaded. Stops the backend."""


def config_dir() -> Path | None:
    """The configuration directory, or None if there is none."""
    setting = os.environ.get("DOOZ_CONFIG")
    if not setting:
        return DEFAULT_CONFIG_DIR if DEFAULT_CONFIG_DIR.is_dir() else None
    path = Path(setting)
    if not path.is_dir():
        raise ConfigError(f"The config directory {path} (DOOZ_CONFIG) does not exist.")
    return path


def load_files[M: BaseModel](
    directory: Path | None, model: type[M], kind: str, error: type[ConfigError]
) -> dict[str, tuple[Path, M]]:
    """Reads every YAML and JSON file in directory as a model, keyed by id.

    The result is ordered by id and keeps each file's path for error
    messages. A missing directory means no files. kind ("workflow") is used
    in messages; error is the exception raised for the first problem found.
    """
    if directory is None or not directory.is_dir():
        return {}
    files: dict[str, tuple[Path, M]] = {}
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in EXTENSIONS or not path.is_file():
            continue
        id = path.stem
        if not ID_PATTERN.match(id):
            raise error(
                f"{path}: the file name is the {kind} id, and must be lowercase "
                "letters, digits, '-' and '_' (at most 64), starting with a "
                "letter or digit."
            )
        if id in files:
            raise error(f"{path}: {kind} id {id} is already defined by {files[id][0]}.")
        files[id] = (path, _load_file(path, model, error))
    return dict(sorted(files.items()))


def _load_file[M: BaseModel](path: Path, model: type[M], error: type[ConfigError]) -> M:
    try:
        text = path.read_text(encoding="utf-8")
        data = (
            json.loads(text) if path.suffix.lower() == ".json" else yaml.safe_load(text)
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, yaml.YAMLError) as e:
        raise error(f"{path}: cannot read the file: {e}") from e
    try:
        return model.model_validate(data)
    except ValidationError as e:
        raise error(f"{path}: {_describe(e)}") from e


def _describe(error: ValidationError) -> str:
    """'stages[1].category: Input should be 'todo', ...' for each error."""
    messages = []
    for e in error.errors():
        location = ""
        for part in e["loc"]:
            if part == "[key]":  # the key of a map entry, not its value
                location += " (the key)"
            else:
                location += f"[{part}]" if isinstance(part, int) else f".{part}"
        messages.append(f"{location.lstrip('.') or 'file'}: {e['msg']}")
    return "; ".join(messages)
