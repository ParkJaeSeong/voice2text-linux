# AppImage Packaging Design

## Goal

Distribute the X11 Voice2Text GUI as an x86_64 AppImage that runs without a
project checkout, virtual environment, or `pip install`. Speech-model weights
must never be embedded in the AppImage.

## Packaging boundary

The AppImage will contain the application Python code, a bundled Python
runtime, and only the Qt modules required by the current GUI (`QtCore`,
`QtGui`, `QtWidgets`) plus the X11 `xcb` platform plugin. Build-only packages,
test tools, unused Qt modules, translations, caches, and model weights are
excluded.

The first use of a selected Whisper model continues to download its weights to
the user's Hugging Face cache. Qwen remains an optional local runtime and is
not bundled: its PyTorch dependency would dominate the portable application's
size. When Qwen is selected without that runtime, the existing actionable
installation error remains the behavior.

## Build pipeline

1. Create a clean production virtual environment from the project metadata
   using the `gui` extra only.
2. Use `pyside6-deploy`/Nuitka to create a standalone executable and collect
   only the imported Qt modules and required platform plugin.
3. Construct an AppDir with a desktop entry, icon, and launcher that sets Qt
   plugin paths relative to the mounted AppImage.
4. Use `linuxdeploy` and `appimagetool` to emit
   `dist/Voice2Text-x86_64.AppImage`.
5. Inspect the AppImage contents and run a smoke test with a temporary config
   directory. The build must reject accidental model-cache inclusion.

The pipeline will be a reproducible repository script plus a GitHub Actions
workflow that uploads the generated AppImage as a release artifact. It will
build on Ubuntu 22.04 to preserve compatibility with newer distributions.

## Runtime behavior

The AppImage launcher starts the existing system-tray GUI. It uses the user's
own PipeWire/ALSA stack, X11 session, and clipboard provider. It does not
bundle low-level audio drivers or bypass desktop security restrictions.

On Ubuntu 24.04 and similarly configured distributions, users may need the
host's FUSE compatibility runtime (`libfuse2t64`) to mount an AppImage. The
README will document this and the `--appimage-extract-and-run` fallback.

## Size and acceptance criteria

The target is an AppImage below 700 MB before model download. The model cache
is outside the artifact and is not counted toward its size. Acceptance checks:

- `dist/Voice2Text-x86_64.AppImage` exists and is executable.
- It starts the GUI on an X11 desktop without a repository or `.venv`.
- It contains no Hugging Face model weight files.
- Whisper remains functional after its ordinary first-run model download.
- The source checkout's existing editable-install workflow remains supported.

## Non-goals

- Wayland global-hotkey support.
- Bundling Qwen/PyTorch or any Whisper/Qwen model weights.
- Native OS installers (`.deb`, RPM, Flatpak) in this iteration.
