[app]
title = voice2text
project_dir = .
input_file = scripts/appimage_entry.py
exec_directory =
icon = packaging/voice2text.svg

[python]
python_path =
packages = Nuitka>=2.7,<3

[qt]
modules = Core,Gui,Widgets
plugins = platforms

[nuitka]
mode = standalone
extra_args = --quiet --noinclude-qt-translations --include-package=voice2text_linux
