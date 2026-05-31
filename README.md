# XP Desktop Launcher

![XP Desktop Launcher screenshot](2026_06_01_15_09_21_Desktop_Shortcut_Launcher.PNG)

This repo contains two approaches for the same idea: show category icons on the Windows XP desktop and open shortcut lists from them.

## Main Python launcher

`tray_launcher.py` is the current launcher. It avoids Internet Explorer/Active Desktop and uses Tkinter plus pywin32 instead.

What it does:

- Shows the category icons at the top of the desktop.
- Scans only `.lnk` files from each category folder at startup.
- Builds each popup list once at startup.
- Launches shortcuts through Windows.
- Extracts shortcut icons into `icon-cache\<shortcut name>.ico`.
- Adds a tray icon with Show/Hide and Exit.
- Writes `tray_launcher.log` only for startup scanning and errors.

Run it on XP with `pythonw.exe` when you do not want a console window.

Required on XP:

- Python 3.4.4 32-bit
- Pillow 3.4.2 with ImageTk support
- pywin32 build 220 for Python 3.4 32-bit

pywin32 download:

`https://sourceforge.net/projects/pywin32/files/pywin32/Build%20220/pywin32-220.win32-py3.4.exe/download`

Basic checks:

```bat
python -c "import tkinter; print('tkinter OK')"
python -c "from PIL import Image, ImageTk; print('PIL ImageTk OK')"
python -c "import win32api, win32gui, pythoncom; print('pywin32 OK')"
```

## Active Desktop files

`menu.html` is the original Active Desktop/IE version.

`menu2.html` is a second HTML experiment kept for comparison.

`menu.hta` is the HTA version of the same idea.

These three files depend on Internet Explorer/ActiveX behavior on XP, so they are more fragile than the Python launcher.

## Config

`settings.conf` controls paths and list sizing:

```ini
folders_path=
list_item_size=22
list_max_height=288
```

`folders_path`:

- Empty means category folders are beside the script.
- Set it to another folder to read category folders from there.

`list_item_size`:

- Controls each list row height.
- The list icon size and text size follow this value.

`list_max_height`:

- Caps each category list height.
- If a category has more items than fit in that height, that list becomes scrollable.

## Folder layout

Expected category folders are:

- `Games`
- `System Tools`
- `Browsers`
- `Apps`
- `Utilities`

Only `.lnk` files in those folders are listed.

Category images and fallback icons live in `icons\`.
