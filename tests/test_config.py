from voice2text_linux.config import Config, load_config, save_config


def test_config_round_trip(tmp_path):
    path = tmp_path / "config.json"
    expected = Config(hotkey="f9", press_enter_after_paste=True)
    save_config(expected, path)
    assert load_config(path) == expected


def test_config_ignores_future_keys(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"hotkey":"f7", "unknown": true}', encoding="utf-8")
    assert load_config(path).hotkey == "f7"
