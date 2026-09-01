import tomllib
from pathlib import Path


def test_gui_extra_uses_pyside_essentials_without_addons():
    project = tomllib.loads(Path("pyproject.toml").read_text())
    dependencies = project["project"]["optional-dependencies"]["gui"]

    assert dependencies == ["PySide6_Essentials>=6.7,<7"]
