from pathlib import Path


def test_builder_excludes_model_directories_and_uses_direct_appimage_tooling():
    text = Path("scripts/build-appimage.sh").read_text()

    assert "pyside6-deploy" in text
    assert "appimagetool" in text
    assert "linuxdeploy" not in text
    assert ".cache/huggingface" not in text
    assert "Qwen" not in text


def test_apprun_sets_bundled_qt_plugin_path():
    text = Path("packaging/AppRun").read_text()

    assert "QT_PLUGIN_PATH" in text
    assert 'exec "$APPDIR/usr/bin/voice2text" "$@"' in text
