# AppImage Packaging Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a model-free x86_64 AppImage for the Voice2Text X11 GUI.

**Architecture:** A dedicated Python entry point will be frozen with `pyside6-deploy`/Nuitka so only the Qt modules reachable from the tray GUI are collected. A shell build script will create an AppDir around that executable and use `linuxdeploy`/`appimagetool` to create the AppImage. Model files remain exclusively in the user's Hugging Face cache.

**Tech Stack:** Python 3.12, PySide6, pyside6-deploy, Nuitka, linuxdeploy, appimagetool, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-09-01-appimage-packaging-design.md`

## Global Constraints

- Target Linux x86_64 and X11 only.
- Bundle only `QtCore`, `QtGui`, `QtWidgets`, and the required `xcb` platform plugin.
- Never bundle Hugging Face, Whisper, or Qwen model-weight files.
- Keep Qwen/PyTorch out of the default AppImage; selecting Qwen retains the existing install guidance.
- Target an artifact under 700 MB before model download.
- Preserve editable-install and `voice2text --daemon` workflows.

---

### Task 1: Add AppImage metadata and a testable entry point

**Files:**
- Create: `packaging/voice2text.desktop`
- Create: `packaging/voice2text.svg`
- Create: `scripts/appimage_entry.py`
- Create: `tests/test_appimage_metadata.py`

**Interfaces:**
- Produces `scripts/appimage_entry.py`, an executable module that imports and invokes `voice2text_linux.app.main()`.
- Produces an AppStream-compatible desktop entry whose `Exec` is `voice2text` and `Icon` is `voice2text`.

- [ ] **Step 1: Write the failing metadata test**

```python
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
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `pytest tests/test_appimage_metadata.py::test_desktop_entry_names_appimage_launcher -v`

Expected: FAIL because `packaging/voice2text.desktop` does not exist.

- [ ] **Step 3: Add desktop assets and entry point**

Create a desktop entry with `Name=Voice2Text`, Korean comment text, `Terminal=false`, `Categories=Utility;AudioVideo;`, `StartupNotify=true`, `Exec=voice2text`, and `Icon=voice2text`. Create a scalable microphone SVG named `voice2text.svg`. Add this exact entry module:

```python
#!/usr/bin/env python3
from voice2text_linux.app import main


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the metadata and existing configuration tests**

Run: `pytest tests/test_appimage_metadata.py tests/test_config.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packaging scripts/appimage_entry.py tests/test_appimage_metadata.py
git commit -m "feat: add AppImage desktop metadata"
```

### Task 2: Create the minimal-Qt AppImage builder

**Files:**
- Create: `scripts/build-appimage.sh`
- Create: `packaging/AppRun`
- Create: `packaging/pysidedeploy.spec`
- Modify: `pyproject.toml`
- Create: `tests/test_appimage_builder.py`

**Interfaces:**
- Consumes `scripts/appimage_entry.py`, `packaging/voice2text.desktop`, and `packaging/voice2text.svg`.
- Produces `dist/Voice2Text-x86_64.AppImage`.
- Accepts `APPIMAGE_WORKDIR` as a disposable build path and `APPIMAGE_OUTPUT_DIR` as the artifact destination.

- [ ] **Step 1: Write failing static builder tests**

```python
from pathlib import Path


def test_builder_excludes_model_directories_and_uses_qt_deployer():
    text = Path("scripts/build-appimage.sh").read_text()
    assert "pyside6-deploy" in text
    assert "linuxdeploy" in text
    assert "appimagetool" in text
    assert ".cache/huggingface" not in text
    assert "Qwen" not in text


def test_apprun_sets_bundled_qt_plugin_path():
    text = Path("packaging/AppRun").read_text()
    assert "QT_PLUGIN_PATH" in text
    assert 'exec "$APPDIR/usr/bin/voice2text" "$@"' in text
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_appimage_builder.py -v`

Expected: FAIL because the builder and AppRun files do not exist.

- [ ] **Step 3: Define production-only build dependencies**

Add an `appimage-build` optional dependency group containing pinned-compatible `pyside6-deploy` and `Nuitka`. Do not add `qwen-asr`, `torch`, test dependencies, or model packages to this group.

- [ ] **Step 4: Implement AppRun and deployment configuration**

Make `packaging/AppRun` resolve `APPDIR` from its own location, set `QT_PLUGIN_PATH="$APPDIR/usr/plugins"`, set `QT_QPA_PLATFORM_PLUGIN_PATH="$APPDIR/usr/plugins/platforms"`, and execute `"$APPDIR/usr/bin/voice2text" "$@"`. Configure `pyside6-deploy` to compile `scripts/appimage_entry.py`, include project package data, and deploy the `xcb` platform plugin without collecting unused Qt modules.

- [ ] **Step 5: Implement the builder script**

Write a bash script with `set -euo pipefail` that:

1. Verifies `python3`, `pyside6-deploy`, `linuxdeploy`, and `appimagetool` are available.
2. Creates a clean production virtual environment under `APPIMAGE_WORKDIR/venv` and installs `.[gui,appimage-build]`.
3. Runs `pyside6-deploy` with the deployment spec into `APPIMAGE_WORKDIR/deploy`.
4. Constructs `APPIMAGE_WORKDIR/AppDir/usr/bin`, `usr/share/applications`, `usr/share/icons/hicolor/scalable/apps`, and `usr/plugins`.
5. Copies only the frozen `voice2text` executable, its shared libraries, required Qt plugins, AppRun, desktop entry, and SVG to the AppDir.
6. Uses `linuxdeploy --appdir ... --output appimage` or `appimagetool` to create `Voice2Text-x86_64.AppImage` under `APPIMAGE_OUTPUT_DIR`.
7. Fails if `find AppDir -path '*huggingface*' -o -path '*models--*'` finds a result, or if the artifact exceeds `700 * 1024 * 1024` bytes.

- [ ] **Step 6: Run static tests and shell syntax validation**

Run: `pytest tests/test_appimage_builder.py -v && bash -n scripts/build-appimage.sh packaging/AppRun`

Expected: PASS with no syntax errors.

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml packaging/AppRun packaging/pysidedeploy.spec scripts/build-appimage.sh tests/test_appimage_builder.py
git commit -m "feat: add minimal Qt AppImage builder"
```

### Task 3: Add repeatable CI artifact builds and user documentation

**Files:**
- Create: `.github/workflows/appimage.yml`
- Modify: `README.md`
- Create: `tests/test_appimage_workflow.py`

**Interfaces:**
- Consumes `scripts/build-appimage.sh`.
- Produces a downloadable `Voice2Text-x86_64.AppImage` GitHub Actions artifact for manual and tagged builds.

- [ ] **Step 1: Write failing workflow/documentation tests**

```python
from pathlib import Path


def test_workflow_uploads_named_appimage_artifact():
    workflow = Path(".github/workflows/appimage.yml").read_text()
    assert "workflow_dispatch:" in workflow
    assert "ubuntu-22.04" in workflow
    assert "actions/upload-artifact" in workflow
    assert "Voice2Text-x86_64.AppImage" in workflow


def test_readme_documents_model_free_appimage_usage():
    readme = Path("README.md").read_text(encoding="utf-8")
    assert "AppImage" in readme
    assert "chmod +x" in readme
    assert "libfuse2t64" in readme
    assert "모델" in readme
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_appimage_workflow.py -v`

Expected: FAIL because the workflow and AppImage documentation do not exist.

- [ ] **Step 3: Add GitHub Actions workflow**

Create a workflow triggered by `workflow_dispatch` and tags matching `v*`. Run it on `ubuntu-22.04`; install build prerequisites; install `.[gui,appimage-build]`; fetch verified linuxdeploy/appimagetool assets; execute `scripts/build-appimage.sh`; run the artifact with `--appimage-extract-and-run --help`; upload `dist/Voice2Text-x86_64.AppImage` under the same artifact name. Publish the file as a GitHub release asset for tag builds.

- [ ] **Step 4: Document use and limitations**

Add an AppImage section to README with download, `chmod +x`, and launch commands; state that first use downloads the selected model to the user's cache and that neither Whisper nor Qwen weights are inside the artifact. Document Ubuntu 24.04's FUSE compatibility runtime (`libfuse2t64`) requirement and the extraction fallback. Retain source-install instructions and explain that Qwen requires its separate runtime installation.

- [ ] **Step 5: Run all tests and inspect workflow syntax**

Run: `pytest -v && python3 -c 'import yaml; yaml.safe_load(open(".github/workflows/appimage.yml"))'`

Expected: PASS. If PyYAML is unavailable, use `ruby -e 'require "yaml"; YAML.load_file(".github/workflows/appimage.yml")'`.

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/appimage.yml README.md tests/test_appimage_workflow.py
git commit -m "ci: build and publish AppImage artifacts"
```

### Task 4: Build and validate the artifact locally

**Files:**
- Modify: `scripts/build-appimage.sh` only if validation discovers a reproducible packaging defect.

**Interfaces:**
- Consumes all previous packaging assets.
- Produces `dist/Voice2Text-x86_64.AppImage` under 700 MB with no embedded model weights.

- [ ] **Step 1: Build from a clean disposable directory**

Run: `APPIMAGE_WORKDIR="$(mktemp -d)" APPIMAGE_OUTPUT_DIR="$PWD/dist" scripts/build-appimage.sh`

Expected: `dist/Voice2Text-x86_64.AppImage` is created.

- [ ] **Step 2: Verify artifact properties**

Run: `test -x dist/Voice2Text-x86_64.AppImage && test "$(stat -c%s dist/Voice2Text-x86_64.AppImage)" -lt 734003200 && dist/Voice2Text-x86_64.AppImage --appimage-extract && ! find squashfs-root -type f \( -iname '*.bin' -o -iname '*.safetensors' -o -iname '*.pt' \) | grep -q .`

Expected: executable artifact smaller than 700 MB, extraction succeeds, and no model-weight file is present.

- [ ] **Step 3: Smoke-test the bundled command without opening the GUI**

Run: `squashfs-root/AppRun --help`

Expected: the `voice2text` CLI help text includes `--daemon` and `--diagnose`.

- [ ] **Step 4: Run the complete test suite**

Run: `pytest -v`

Expected: PASS.

- [ ] **Step 5: Commit any validation fix and generated artifact policy**

Do not commit the generated AppImage or `squashfs-root`. If a source change was needed, commit only source, test, and documentation files:

```bash
git add scripts tests README.md pyproject.toml packaging .github
git commit -m "fix: validate portable AppImage build"
```
