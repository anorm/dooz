from pathlib import Path

import pytest

from dooz.app import create_app
from dooz.config import ConfigError, config_dir


def test_config_dir_from_setting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DOOZ_CONFIG", str(tmp_path))
    assert config_dir() == tmp_path


def test_missing_config_dir_is_an_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DOOZ_CONFIG", str(tmp_path / "nope"))
    with pytest.raises(ConfigError, match="does not exist"):
        config_dir()


def test_default_is_config_if_it_exists(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("DOOZ_CONFIG", raising=False)
    monkeypatch.chdir(tmp_path)
    assert config_dir() is None
    (tmp_path / "config").mkdir()
    assert config_dir() == Path("config")


def test_app_loads_workflows_from_dooz_config(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "workflows").mkdir()
    (tmp_path / "workflows" / "mini.yaml").write_text(
        "name: Mini\nstages:\n  - {id: x, name: X, category: todo}\n"
    )
    monkeypatch.setenv("DOOZ_CONFIG", str(tmp_path))
    app = create_app("sqlite://")
    assert list(app.state.workflows) == ["mini"]
