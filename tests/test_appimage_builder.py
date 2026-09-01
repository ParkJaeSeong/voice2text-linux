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


def test_pyside_deploy_spec_uses_a_single_pinned_nuitka_requirement():
    text = Path("packaging/pysidedeploy.spec").read_text()

    assert "packages = Nuitka==2.8.10" in text


def test_builder_exposes_venv_tools_to_nuitka():
    text = Path("scripts/build-appimage.sh").read_text()

    assert 'export PATH="$VENV/bin:$PATH"' in text


def test_builder_collects_pyside_deploy_plugin_directory():
    text = Path("scripts/build-appimage.sh").read_text()

    assert "*/qt-plugins" in text


def test_builder_keeps_only_the_x11_qt_platform_plugin():
    text = Path("scripts/build-appimage.sh").read_text()

    assert 'install -m 0644 "$PLUGIN_DIR/platforms/libqxcb.so"' in text
    assert 'cp -a "$PLUGIN_DIR/." "$APPDIR/usr/plugins/"' not in text
