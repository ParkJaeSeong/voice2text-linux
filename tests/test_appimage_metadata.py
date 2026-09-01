from configparser import ConfigParser
from pathlib import Path


def test_desktop_entry_names_appimage_launcher():
    parser = ConfigParser(interpolation=None)
    parser.read(Path("packaging/voice2text.desktop"))

    entry = parser["Desktop Entry"]
    assert entry["Type"] == "Application"
    assert entry["Exec"] == "voice2text"
    assert entry["Icon"] == "voice2text"
    assert entry["Categories"] == "Utility;AudioVideo;"
