# XP desktop launcher prototype. Run with pythonw.exe to avoid a console window.
#
# Required on Windows XP:
#   Python 3.4.4 32-bit
#   Pillow/PIL with ImageTk support
#   pywin32 for tray icon, .lnk resolving, Desktop path lookup, and launching
#
# Install/test dependencies:
#   python -m pip install Pillow==3.4.2
#   Download pywin32 for Python 3.4 32-bit:
#       https://sourceforge.net/projects/pywin32/files/pywin32/Build%20220/pywin32-220.win32-py3.4.exe/download
#   Install pywin32 from the folder where you downloaded it:
#       pywin32-220.win32-py3.4.exe
#   python -c "import tkinter; print('tkinter OK')"
#   python -c "from PIL import Image, ImageTk; print('PIL ImageTk OK')"
#   python -c "import win32api, win32gui, pythoncom; print('pywin32 OK')"

import os
import sys
import time
import traceback
import ctypes
from ctypes import wintypes
import subprocess


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def log_path():
    return os.path.join(app_dir(), "tray_launcher.log")


class LogStream(object):
    def __init__(self, name):
        self.name = name

    def write(self, text):
        if not text:
            return

        try:
            if not isinstance(text, str):
                text = str(text)
            handle = open(log_path(), "a")
            try:
                handle.write(text)
            finally:
                handle.close()
        except Exception:
            pass

    def flush(self):
        pass


def log(message):
    try:
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        handle = open(log_path(), "a")
        try:
            handle.write("[%s] %s\r\n" % (timestamp, message))
        finally:
            handle.close()
    except Exception:
        pass


def log_exception(context):
    try:
        details = traceback.format_exc().replace("\r", " ").replace("\n", " | ")
        log("%s: %s" % (context, details))
    except Exception:
        pass


def uncaught_exception(exc_type, exc_value, exc_traceback):
    try:
        log("uncaught exception follows")
        traceback.print_exception(exc_type, exc_value, exc_traceback)
    except Exception:
        pass


def enable_file_logging():
    sys.stdout = LogStream("stdout")
    sys.stderr = LogStream("stderr")
    sys.excepthook = uncaught_exception
    log("")
    log("file logging enabled")


enable_file_logging()

# If running on Windows with a console python.exe, relaunch under pythonw.exe
# to avoid showing a terminal window. Use an env var to avoid relaunch loops.
try:
    if os.name == "nt" and os.environ.get("TRAY_LAUNCHER_RELAUNCHED") != "1":
        exe = os.path.basename(sys.executable).lower()
        if exe == "python.exe":
            pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = "pythonw.exe"
            try:
                os.environ["TRAY_LAUNCHER_RELAUNCHED"] = "1"
                subprocess.Popen([pythonw] + sys.argv, close_fds=True)
                # parent should exit immediately so no console remains
                sys.exit(0)
            except Exception:
                # if relaunch fails, continue running (console will remain)
                pass
except Exception:
    # best-effort only
    pass

try:
    import tkinter as tk
    import tkinter.font as tkfont
except Exception:
    log_exception("tkinter import failed")
    raise
log("tkinter import ok")

try:
    from PIL import Image
    log("PIL Image import ok")
    from PIL import ImageTk
    log("PIL ImageTk import ok")
except Exception:
    log_exception("PIL import failed")
    raise

try:
    import pythoncom
    log("pythoncom import ok")
    import win32api
    log("win32api import ok")
    import win32con
    log("win32con import ok")
    import win32gui
    log("win32gui import ok")
    import win32gui_struct
    log("win32gui_struct import ok")
    from win32com.shell import shell, shellcon
    log("win32com.shell import ok")
    try:
        pythoncom.CoInitialize()
        log("pythoncom CoInitialize ok")
    except Exception:
        log_exception("pythoncom CoInitialize failed")
except Exception:
    log_exception("pywin32 import failed")
    raise


APP_NAME = "Desktop Shortcut Launcher"
WM_TRAYICON = 1024 + 20
TRAY_UID = 1
WINDOW_WIDTH = 820
WINDOW_HEIGHT = 520
LIST_WIDTH = 246
LIST_HEIGHT = 288
DEFAULT_LIST_ITEM_SIZE = 22
DEFAULT_LIST_MAX_HEIGHT = LIST_HEIGHT

CATEGORIES = [
    ("Games", "games-icon.png"),
    ("System Tools", "tools-icon.png"),
    ("Browsers", "browsers-icon.png"),
    ("Apps", "apps-icon.png"),
    ("Utilities", "utilities-icon.png"),
]

TRANSPARENT_COLOR = "#ff00ff"
LIST_BG = "#ffffe1"
SELECT_BG = "#316ac5"
SETTINGS_FILE = "settings.conf"
ICONS_FOLDER = "icons"


class SIZE(ctypes.Structure):
    _fields_ = [
        ("cx", ctypes.c_long),
        ("cy", ctypes.c_long),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 1),
    ]


class BITMAP(ctypes.Structure):
    _fields_ = [
        ("bmType", ctypes.c_long),
        ("bmWidth", ctypes.c_long),
        ("bmHeight", ctypes.c_long),
        ("bmWidthBytes", ctypes.c_long),
        ("bmPlanes", wintypes.WORD),
        ("bmBitsPixel", wintypes.WORD),
        ("bmBits", ctypes.c_void_p),
    ]


class ICONINFO(ctypes.Structure):
    _fields_ = [
        ("fIcon", wintypes.BOOL),
        ("xHotspot", wintypes.DWORD),
        ("yHotspot", wintypes.DWORD),
        ("hbmMask", wintypes.HBITMAP),
        ("hbmColor", wintypes.HBITMAP),
    ]


def log_environment():
    log("starting %s" % APP_NAME)
    log("python=%s" % sys.version.replace("\r", " ").replace("\n", " "))
    log("executable=%s" % sys.executable)
    log("app_dir=%s" % app_dir())
    log("folders_base=%s" % folders_base_path())
    log("icons_dir=%s" % icons_dir())
    log("list_item_size=%s" % list_item_size())
    log("list_max_height=%s" % list_max_height())
    log("tkinter available=True")
    log("PIL ImageTk available=True")
    log("pywin32 available=True")


def read_settings():
    settings = {}
    path = os.path.join(app_dir(), SETTINGS_FILE)

    if not os.path.exists(path):
        log("settings missing path=%s" % path)
        return settings

    try:
        handle = open(path, "r")
        try:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                settings[key.strip().lower()] = value.strip()
        finally:
            handle.close()
    except Exception:
        log_exception("read settings failed path=%s" % path)

    return settings


def folders_base_path():
    settings = read_settings()
    configured = settings.get("folders_path", "")

    if configured:
        return configured

    return app_dir()


def list_item_size():
    settings = read_settings()
    configured = settings.get("list_item_size", "")

    try:
        value = int(configured)
    except Exception:
        value = DEFAULT_LIST_ITEM_SIZE

    if value < 16:
        value = 16
    if value > 48:
        value = 48

    return value


def list_max_height():
    settings = read_settings()
    configured = settings.get("list_max_height", "")

    try:
        value = int(configured)
    except Exception:
        value = DEFAULT_LIST_MAX_HEIGHT

    if value < 48:
        value = 48
    if value > WINDOW_HEIGHT:
        value = WINDOW_HEIGHT

    return value


def icons_dir():
    return os.path.join(app_dir(), ICONS_FOLDER)


def icon_cache_dir():
    return os.path.join(app_dir(), "icon-cache")


def safe_file_name(text):
    result = []

    for character in text:
        if character in "\\/:*?\"<>|":
            result.append("_")
        else:
            result.append(character)

    return "".join(result)


def shortcut_folder(category_name):
    return os.path.join(folders_base_path(), category_name)


def list_shortcuts(category_name):
    folder = shortcut_folder(category_name)
    log("scan category=%s folder=%s" % (category_name, folder))

    if not os.path.isdir(folder):
        log("folder missing category=%s folder=%s" % (category_name, folder))
        return []

    entries = []
    try:
        for name in os.listdir(folder):
            if name.lower().endswith(".lnk"):
                entries.append((os.path.splitext(name)[0], os.path.join(folder, name)))
    except Exception:
        log_exception("list_shortcuts failed category=%s folder=%s" % (category_name, folder))
        return []

    entries.sort(key=lambda item: item[0].lower())
    log("scan complete category=%s count=%d" % (category_name, len(entries)))
    return entries


def resolve_shortcut(path):
    try:
        shortcut = pythoncom.CoCreateInstance(
            shell.CLSID_ShellLink,
            None,
            pythoncom.CLSCTX_INPROC_SERVER,
            shell.IID_IShellLink,
        )
        persist_file = shortcut.QueryInterface(pythoncom.IID_IPersistFile)
        persist_file.Load(path)
        target = shortcut.GetPath(shell.SLGP_UNCPRIORITY)[0]
        arguments = shortcut.GetArguments()
        working_directory = shortcut.GetWorkingDirectory()
        return target, arguments, working_directory
    except Exception:
        log_exception("resolve shortcut failed path=%s" % path)
        return "", "", ""


def resolve_shortcut_target(path):
    return resolve_shortcut(path)[0]


def launch_shortcut(path):
    try:
        log("launch requested path=%s" % path)

        # Preserve all launch metadata from the .lnk. In particular, games often
        # load config files relative to their working directory (the shortcut's
        # "Start in" value), not relative to the executable path.
        target = ""
        arguments = ""
        working_directory = ""
        try:
            target, arguments, working_directory = resolve_shortcut(path)
        except Exception:
            log_exception("shortcut resolve attempt failed for %s" % path)

        if not target:
            target = path
        elif not working_directory:
            # Explorer effectively gives ordinary shortcuts a useful default.
            # ShellExecute otherwise inherits our app directory, which makes a
            # game look for files such as config.txt beside this launcher.
            working_directory = os.path.dirname(target)

        log("launch resolved target=%s working_directory=%s" % (target, working_directory))

        # Call ShellExecute with the resolved target (do NOT add extra quotes;
        # ShellExecute accepts spaces in paths).
        result = win32api.ShellExecute(
            0,
            "open",
            target,
            arguments or None,
            working_directory or None,
            win32con.SW_SHOWNORMAL,
        )
        try:
            log("ShellExecute result=%s" % str(result))
            if isinstance(result, int) and result <= 32:
                log("ShellExecute returned error code %s" % result)
        except Exception:
            pass

    except Exception:
        log_exception("launch ShellExecute failed path=%s" % path)


class TrayIcon(object):
    def __init__(self, app):
        self.app = app
        self.class_atom = None
        self.hwnd = None
        self.menu = None

    def create(self):
        try:
            log("tray create started")
            message_map = {
                WM_TRAYICON: self.on_tray_notify,
                win32con.WM_COMMAND: self.on_command,
                win32con.WM_DESTROY: self.on_destroy,
            }

            window_class = win32gui.WNDCLASS()
            window_class.hInstance = win32api.GetModuleHandle(None)
            window_class.lpszClassName = "DesktopShortcutLauncherTray"
            window_class.lpfnWndProc = message_map
            self.class_atom = win32gui.RegisterClass(window_class)

            self.hwnd = win32gui.CreateWindow(
                self.class_atom,
                APP_NAME,
                0,
                0,
                0,
                win32con.CW_USEDEFAULT,
                win32con.CW_USEDEFAULT,
                0,
                0,
                window_class.hInstance,
                None,
            )

            icon = self.load_icon()
            flags = win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP
            nid = (self.hwnd, TRAY_UID, flags, WM_TRAYICON, icon, APP_NAME)
            win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, nid)
            log("tray create ok hwnd=%s" % self.hwnd)
            return True
        except Exception:
            log_exception("tray create failed")
            return False

    def load_icon(self):
        icon_path = os.path.join(icons_dir(), "$i.ico")
        if not os.path.exists(icon_path):
            raise RuntimeError("required tray icon missing: %s" % icon_path)

        return win32gui.LoadImage(
            0,
            icon_path,
            win32con.IMAGE_ICON,
            16,
            16,
            win32con.LR_LOADFROMFILE,
        )

    def on_tray_notify(self, hwnd, msg, wparam, lparam):
        # Do not call Tk methods from this pywin32 window procedure.
        #
        # On XP this tray callback runs inside the hidden Win32 notification
        # window, not inside Tk's event loop. Earlier versions called Tk
        # methods here directly, and then tried root.after(0, ...) as a softer
        # bridge. Both were still unsafe: clicking the tray icon could terminate
        # pythonw.exe before Python had a chance to write a traceback. The
        # symptom was a silent process exit with no useful log after a tray
        # click.
        #
        # The stable approach is to keep this callback tiny and Win32-only:
        # append a plain string to LauncherApp.tray_actions and return. The Tk
        # timer in pump_win32_messages later drains that queue from the Tk side
        # of the program, where show/hide/menu/exit calls are safe.
        try:
            if lparam == win32con.WM_RBUTTONUP:
                self.app.queue_tray_action("menu")
            elif lparam == win32con.WM_LBUTTONUP:
                self.app.queue_tray_action("toggle")
        except Exception:
            log_exception("tray notify failed")

        return True

    def show_menu(self):
        try:
            self.menu = win32gui.CreatePopupMenu()
            toggle_text = "Hide" if self.app.is_visible() else "Show"
            win32gui.AppendMenu(self.menu, win32con.MF_STRING, 1001, toggle_text)
            win32gui.AppendMenu(self.menu, win32con.MF_SEPARATOR, 0, "")
            win32gui.AppendMenu(self.menu, win32con.MF_STRING, 1003, "Exit")

            pos = win32gui.GetCursorPos()
            win32gui.SetForegroundWindow(self.hwnd)
            command = win32gui.TrackPopupMenu(
                self.menu,
                win32con.TPM_LEFTALIGN | win32con.TPM_RIGHTBUTTON | win32con.TPM_RETURNCMD,
                pos[0],
                pos[1],
                0,
                self.hwnd,
                None,
            )
            win32gui.PostMessage(self.hwnd, win32con.WM_NULL, 0, 0)

            if command == 1001:
                self.app.queue_tray_action("toggle")
            elif command == 1003:
                self.app.queue_tray_action("exit")
        except Exception:
            log_exception("tray menu failed")

    def on_command(self, hwnd, msg, wparam, lparam):
        try:
            command = wparam & 0xffff

            if command == 1001:
                self.app.queue_tray_action("toggle")
            elif command == 1003:
                self.app.queue_tray_action("exit")
        except Exception:
            log_exception("tray command failed")

        return True

    def on_destroy(self, hwnd, msg, wparam, lparam):
        self.remove()
        return True

    def remove(self):
        if self.hwnd and win32gui:
            try:
                nid = (self.hwnd, TRAY_UID)
                win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, nid)
            except Exception:
                log_exception("tray remove failed")


class LauncherApp(object):
    def __init__(self):
        log_environment()
        self.root = tk.Tk()
        self.root.report_callback_exception = self.report_callback_exception
        self.root.title(APP_NAME)
        self.root.overrideredirect(True)
        self.root.configure(bg=TRANSPARENT_COLOR)
        self.root.protocol("WM_DELETE_WINDOW", self.hide)

        try:
            self.root.wm_attributes("-toolwindow", True)
        except Exception:
            log_exception("wm_attributes -toolwindow failed")

        try:
            self.root.wm_attributes("-transparentcolor", TRANSPARENT_COLOR)
        except Exception:
            log_exception("wm_attributes -transparentcolor failed")

        self.icons = {}
        self.active_list = None
        self.active_category = None
        self.list_frames = {}
        self.category_items = {}
        self.clear_after_id = None
        self.shutting_down = False
        self.tray_actions = []
        self.category_shortcuts = {}
        self.list_sizes = {}
        self.list_item_size = list_item_size()
        self.list_max_height = list_max_height()
        self.list_icon_size = max(12, self.list_item_size - 6)
        self.list_icon_slot_width = self.list_icon_size + 4
        self.list_font_size = max(7, int((self.list_item_size - 6) / 2))
        self.list_font = ("Tahoma", self.list_font_size)
        self.tray = TrayIcon(self)
        self.build_ui()
        self.create_all_list_frames()
        self.position_window()
        self.root.bind("<Leave>", self.safe_callback(lambda event: self.schedule_clear_list(), "root leave"))
        self.root.bind("<Enter>", self.safe_callback(lambda event: self.cancel_clear_list(), "root enter"))

    def build_ui(self):
        self.category_bar = tk.Frame(self.root, bg=TRANSPARENT_COLOR, bd=0, highlightthickness=0)
        self.category_bar.pack(side=tk.TOP)

        for category_name, icon_file in CATEGORIES:
            item = tk.Frame(self.category_bar, width=112, height=132, bg=TRANSPARENT_COLOR)
            self.category_items[category_name] = item
            item.pack(side=tk.LEFT, padx=6, pady=6)
            item.pack_propagate(False)

            icon = self.load_category_icon(icon_file)
            if icon:
                label = tk.Label(item, image=icon, bg=TRANSPARENT_COLOR, bd=0)
                label.image = icon
            else:
                label = tk.Label(
                    item,
                    text=category_name,
                    width=12,
                    height=5,
                    bg="#ffffe1",
                    fg="#000000",
                    bd=1,
                    relief=tk.RAISED,
                )

            label.pack(side=tk.TOP)

            text_icon = self.load_category_text(category_name)
            text = tk.Label(item, image=text_icon, bg=TRANSPARENT_COLOR, bd=0)
            text.image = text_icon
            text.pack(side=tk.TOP)

            for widget in (item, label, text):
                widget.bind(
                    "<Enter>",
                    self.safe_callback(
                        lambda event, name=category_name, owner=item: self.show_category(name, owner),
                        "category enter:%s" % category_name,
                    ),
                )
                widget.bind(
                    "<Leave>",
                    self.safe_callback(lambda event: self.schedule_clear_list(), "category leave:%s" % category_name),
                )

    def create_all_list_frames(self):
        log("startup list generation begin")
        self.scan_all_shortcuts()
        self.calculate_list_sizes()
        for category_name, icon_file in CATEGORIES:
            self.list_frames[category_name] = self.create_list_frame(category_name)
        log("startup list generation complete count=%d" % len(self.list_frames))

    def scan_all_shortcuts(self):
        self.category_shortcuts = {}
        for category_name, icon_file in CATEGORIES:
            self.category_shortcuts[category_name] = list_shortcuts(category_name)

    def calculate_list_sizes(self):
        try:
            measure_font = tkfont.Font(family="Tahoma", size=self.list_font_size)
        except Exception:
            measure_font = None

        for category_name, icon_file in CATEGORIES:
            shortcuts = self.category_shortcuts.get(category_name, [])
            labels = [label for label, path in shortcuts]
            if not labels:
                labels = ["No shortcuts"]

            widest = 0
            for label in labels:
                try:
                    width = measure_font.measure(label) if measure_font else len(label) * 7
                except Exception:
                    width = len(label) * 7
                if width > widest:
                    widest = width

            list_width = self.list_icon_slot_width + widest + 18
            if list_width < 120:
                list_width = 120
            if list_width > WINDOW_WIDTH:
                list_width = WINDOW_WIDTH

            desired_height = (max(1, len(shortcuts)) * self.list_item_size) + 2
            list_height = desired_height
            scrollable = False
            if list_height > self.list_max_height:
                list_height = self.list_max_height
                scrollable = True
            if list_height < self.list_item_size + 2:
                list_height = self.list_item_size + 2

            self.list_sizes[category_name] = (list_width, list_height)
            log(
                "list size category=%s width=%d height=%d desired_height=%d scrollable=%s"
                % (category_name, list_width, list_height, desired_height, scrollable)
            )

    def load_category_icon(self, icon_file):
        return self.load_photo(os.path.join(icons_dir(), icon_file), (96, 96), "category:" + icon_file, TRANSPARENT_COLOR)

    def load_category_text(self, text):
        cache_key = "category-gdi-text:" + text
        if cache_key in self.icons:
            return self.icons[cache_key]

        try:
            image = self.render_gdi_category_text(text)
            photo = ImageTk.PhotoImage(image)
            self.icons[cache_key] = photo
            return photo
        except Exception:
            log_exception("category GDI text failed text=%s" % text)
            fallback = tk.PhotoImage(width=1, height=1)
            self.icons[cache_key] = fallback
            return fallback

    def render_gdi_category_text(self, text):
        width = 112
        height = 18
        transparent_colorref = 0x00ff00ff

        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32

        screen_dc = user32.GetDC(0)
        memory_dc = gdi32.CreateCompatibleDC(screen_dc)
        bits = ctypes.c_void_p()

        bitmap_info = BITMAPINFO()
        bitmap_info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bitmap_info.bmiHeader.biWidth = width
        bitmap_info.bmiHeader.biHeight = -height
        bitmap_info.bmiHeader.biPlanes = 1
        bitmap_info.bmiHeader.biBitCount = 32
        bitmap_info.bmiHeader.biCompression = 0

        bitmap = gdi32.CreateDIBSection(memory_dc, ctypes.byref(bitmap_info), 0, ctypes.byref(bits), None, 0)
        old_bitmap = gdi32.SelectObject(memory_dc, bitmap)

        brush = gdi32.CreateSolidBrush(transparent_colorref)
        rect = wintypes.RECT(0, 0, width, height)
        user32.FillRect(memory_dc, ctypes.byref(rect), brush)
        gdi32.DeleteObject(brush)

        font = gdi32.CreateFontW(
            -11,
            0,
            0,
            0,
            400,
            0,
            0,
            0,
            1,
            0,
            0,
            3,
            0,
            "Tahoma",
        )
        old_font = gdi32.SelectObject(memory_dc, font)
        gdi32.SetBkMode(memory_dc, 1)

        size = SIZE()
        gdi32.GetTextExtentPoint32W(memory_dc, text, len(text), ctypes.byref(size))
        left = max(0, int((width - size.cx) / 2))
        top = 1

        gdi32.SetTextColor(memory_dc, 0x00000000)
        gdi32.TextOutW(memory_dc, left + 2, top + 2, text, len(text))
        gdi32.TextOutW(memory_dc, left + 1, top + 1, text, len(text))
        gdi32.SetTextColor(memory_dc, 0x00ffffff)
        gdi32.TextOutW(memory_dc, left, top, text, len(text))

        raw = ctypes.string_at(bits, width * height * 4)
        image = Image.frombuffer("RGBA", (width, height), raw, "raw", "BGRA", 0, 1).convert("RGB")

        gdi32.SelectObject(memory_dc, old_font)
        gdi32.SelectObject(memory_dc, old_bitmap)
        gdi32.DeleteObject(font)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(0, screen_dc)

        return image

    def prepare_image_for_xp_key(self, image, path, matte):
        try:
            has_alpha = image.mode in ("RGBA", "LA") or "transparency" in image.info
            if not has_alpha:
                return image.convert("RGB")

            rgba = image.convert("RGBA")

            if matte.lower() != TRANSPARENT_COLOR:
                background = Image.new("RGBA", rgba.size, matte)
                background.paste(rgba, (0, 0), rgba)
                return background.convert("RGB")

            rgb = Image.new("RGB", rgba.size, TRANSPARENT_COLOR)
            source = rgba.load()
            target = rgb.load()
            width, height = rgba.size

            for y in range(height):
                for x in range(width):
                    red, green, blue, alpha = source[x, y]
                    if alpha >= 224:
                        target[x, y] = (red, green, blue)

            return rgb
        except Exception:
            log_exception("image alpha conversion failed path=%s" % path)
            return image

    def load_photo(self, path, size, cache_key, matte=TRANSPARENT_COLOR):
        if cache_key in self.icons:
            return self.icons[cache_key]

        if not os.path.exists(path):
            log("image missing path=%s" % path)
            return None

        try:
            image = Image.open(path)
            image = image.resize(size, Image.ANTIALIAS)
            image = self.prepare_image_for_xp_key(image, path, matte)
            photo = ImageTk.PhotoImage(image)
            self.icons[cache_key] = photo
            return photo
        except Exception:
            log_exception("image PIL load failed path=%s" % path)
            return None

    def extracted_icon_path(self, shortcut_path, target_path):
        if not target_path or not os.path.exists(target_path):
            return ""

        try:
            cache_dir = icon_cache_dir()
            if not os.path.isdir(cache_dir):
                os.makedirs(cache_dir)

            cache_base = os.path.splitext(os.path.basename(shortcut_path))[0]
            cache_name = safe_file_name(cache_base) + ".ico"
            ico_path = os.path.join(cache_dir, cache_name)

            if os.path.exists(ico_path):
                return ico_path

            handle = self.get_explorer_icon_handle(target_path)
            if handle:
                try:
                    if self.save_icon_handle(handle, ico_path):
                        return ico_path
                finally:
                    self.destroy_icon_handle(handle)

            large_icons, small_icons = win32gui.ExtractIconEx(target_path, 0, 1)
            handles = list(large_icons) + list(small_icons)

            for handle in handles:
                try:
                    if handle and self.save_icon_handle(handle, ico_path):
                        return ico_path
                except Exception:
                    log_exception("save extracted icon handle failed target=%s" % target_path)
                finally:
                    self.destroy_icon_handle(handle)

            if os.path.exists(ico_path):
                log("extracted icon target=%s ico=%s" % (target_path, ico_path))
                return ico_path
        except Exception:
            log_exception("extract icon failed target=%s" % target_path)

        return ""

    def save_icon_handle(self, handle, ico_path):
        gdi32 = ctypes.windll.gdi32
        user32 = ctypes.windll.user32
        icon_info = ICONINFO()

        def bitmap_size(bitmap_handle):
            bitmap = BITMAP()
            if not gdi32.GetObjectW(bitmap_handle, ctypes.sizeof(bitmap), ctypes.byref(bitmap)):
                return None
            return int(bitmap.bmWidth), int(bitmap.bmHeight)

        def bitmap_bits(bitmap_handle, width, height):
            screen_dc = None
            try:
                screen_dc = user32.GetDC(0)
                if not screen_dc:
                    return None

                bitmap_info = BITMAPINFO()
                bitmap_info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
                bitmap_info.bmiHeader.biWidth = width
                bitmap_info.bmiHeader.biHeight = -height
                bitmap_info.bmiHeader.biPlanes = 1
                bitmap_info.bmiHeader.biBitCount = 32
                bitmap_info.bmiHeader.biCompression = 0

                buffer_size = width * height * 4
                buffer = ctypes.create_string_buffer(buffer_size)

                # XP-era pywin32 does not expose GetBitmapBits on every build,
                # so use the native GDI GetDIBits API directly.
                rows = gdi32.GetDIBits(
                    screen_dc,
                    bitmap_handle,
                    0,
                    height,
                    buffer,
                    ctypes.byref(bitmap_info),
                    0,
                )
                if rows != height:
                    return None
                return buffer.raw
            finally:
                if screen_dc:
                    try:
                        user32.ReleaseDC(0, screen_dc)
                    except Exception:
                        pass

        try:
            # GetIconInfo exposes the icon's real color bitmap and AND mask.
            # That is the proper XP path: no magenta keying and no fake alpha
            # recovery from drawing over different background colors.
            if not user32.GetIconInfo(int(handle), ctypes.byref(icon_info)):
                return False

            if not icon_info.hbmColor:
                return False

            size = bitmap_size(icon_info.hbmColor)
            if not size:
                return False

            width, height = size
            color_bits = bitmap_bits(icon_info.hbmColor, width, height)
            if not color_bits:
                return False

            rgba = Image.frombuffer("RGBA", (width, height), color_bits, "raw", "BGRA", 0, 1).copy()

            alpha = rgba.split()[3]
            if not alpha.getbbox() and icon_info.hbmMask:
                mask_bits = bitmap_bits(icon_info.hbmMask, width, height)
                if mask_bits:
                    mask = Image.frombuffer("RGB", (width, height), mask_bits, "raw", "BGRX", 0, 1)
                    mask_pixels = mask.load()
                    rgba_pixels = rgba.load()

                    for y in range(height):
                        for x in range(width):
                            red, green, blue, old_alpha = rgba_pixels[x, y]
                            mask_red, mask_green, mask_blue = mask_pixels[x, y]
                            if mask_red or mask_green or mask_blue:
                                rgba_pixels[x, y] = (red, green, blue, 0)
                            else:
                                rgba_pixels[x, y] = (red, green, blue, 255)

            width = max(32, self.list_icon_size)
            height = max(32, self.list_icon_size)
            rgba = rgba.resize((width, height), Image.ANTIALIAS)
            rgba.save(ico_path)
            return os.path.exists(ico_path)
        except Exception:
            log_exception("save icon handle failed ico=%s" % ico_path)
            return False
        finally:
            try:
                if icon_info.hbmColor:
                    gdi32.DeleteObject(icon_info.hbmColor)
                if icon_info.hbmMask:
                    gdi32.DeleteObject(icon_info.hbmMask)
            except Exception:
                pass

    def destroy_icon_handle(self, handle):
        try:
            if handle:
                win32gui.DestroyIcon(handle)
        except Exception:
            pass

    def get_explorer_icon_handle(self, target_path):
        try:
            flags = shellcon.SHGFI_ICON | shellcon.SHGFI_LARGEICON
            info = shell.SHGetFileInfo(target_path, 0, flags)

            if info and info[0]:
                return info[0]
        except Exception:
            log_exception("SHGetFileInfo large icon failed target=%s" % target_path)

        return None

    def load_shortcut_icon(self, shortcut_path):
        target = resolve_shortcut_target(shortcut_path)
        candidates = []

        if target:
            extracted = self.extracted_icon_path(shortcut_path, target)
            if extracted:
                candidates.append(extracted)

            base, extension = os.path.splitext(target)
            candidates.append(base + ".ico")
            candidates.append(os.path.join(os.path.dirname(target), os.path.basename(base) + ".ico"))

        candidates.append(os.path.join(icons_dir(), "$i.ico"))

        for path in candidates:
            cache_key = "shortcut:%s:%d" % (path, self.list_icon_size)
            icon = self.load_photo(path, (self.list_icon_size, self.list_icon_size), cache_key, LIST_BG)
            if icon:
                return icon

        return None

    def position_window(self):
        screen_width = self.root.winfo_screenwidth()
        x = int((screen_width - WINDOW_WIDTH) / 2)
        y = 10
        self.root.geometry("%dx%d+%d+%d" % (WINDOW_WIDTH, WINDOW_HEIGHT, x, y))
        self.root.update_idletasks()

    def safe_callback(self, callback, context=None):
        def wrapper(event=None, *args, **kwargs):
            try:
                return callback(event, *args, **kwargs) if event is not None else callback(*args, **kwargs)
            except Exception:
                log_exception("tk callback failed %s" % (context or getattr(callback, "__name__", "<callback>")))
                return None
        return wrapper

    def show_category(self, category_name, owner):
        self.cancel_clear_list()
        list_width, list_height = self.list_sizes.get(category_name, (LIST_WIDTH, LIST_HEIGHT))

        # Center the popup list under the category icon
        x = owner.winfo_rootx() - self.root.winfo_rootx() + int((owner.winfo_width() - list_width) / 2)
        y = owner.winfo_rooty() - self.root.winfo_rooty() + owner.winfo_height()
        x = max(0, min(x, WINDOW_WIDTH - list_width))
        y = max(0, min(y, WINDOW_HEIGHT - list_height))

        if self.active_list and self.active_category != category_name:
            self.active_list.place_forget()

        frame = self.list_frames[category_name]

        frame.place(x=x, y=y)
        frame.lift()
        self.active_list = frame
        self.active_category = category_name

    def create_list_frame(self, category_name):
        log("create cached list category=%s" % category_name)
        list_width, list_height = self.list_sizes.get(category_name, (LIST_WIDTH, LIST_HEIGHT))
        frame = tk.Frame(
            self.root,
            bg=LIST_BG,
            bd=1,
            relief=tk.SOLID,
            width=list_width,
            height=list_height,
        )
        frame.pack_propagate(False)
        frame.bind(
            "<Enter>",
            self.safe_callback(
                lambda event: self.cancel_clear_list(),
                "frame enter:%s" % category_name,
            ),
        )
        frame.bind(
            "<Leave>",
            self.safe_callback(lambda event: self.schedule_clear_list(), "frame leave:%s" % category_name),
        )

        def wheel_scroll(event, list_canvas=None, name=category_name):
            bbox = list_canvas.bbox("all")
            if not bbox or bbox[3] <= list_canvas.winfo_height():
                return "break"

            delta = 0
            if hasattr(event, "delta") and event.delta:
                delta = -1 if event.delta > 0 else 1
            elif getattr(event, "num", None) == 4:
                delta = -1
            elif getattr(event, "num", None) == 5:
                delta = 1

            if delta:
                list_canvas.yview_scroll(delta * 3, "units")
            return "break"

        canvas = tk.Canvas(
            frame,
            bg=LIST_BG,
            bd=0,
            highlightthickness=0,
            width=list_width - 2,
            height=list_height - 2,
        )
        content = tk.Frame(canvas, bg=LIST_BG)
        content.bind(
            "<Enter>",
            self.safe_callback(
                lambda event: self.cancel_clear_list(),
                "content enter:%s" % category_name,
            ),
        )
        content.bind(
            "<Leave>",
            self.safe_callback(lambda event: self.schedule_clear_list(), "content leave:%s" % category_name),
        )

        window_id = canvas.create_window((0, 0), window=content, anchor="nw")

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        def update_scroll_region(event, list_canvas=canvas, list_content=content, list_window=window_id):
            list_canvas.configure(scrollregion=list_canvas.bbox("all"))
            list_canvas.itemconfigure(list_window, width=list_canvas.winfo_width())

        content.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", update_scroll_region)
        canvas.bind(
            "<Enter>",
            self.safe_callback(
                lambda event: self.cancel_clear_list(),
                "canvas enter:%s" % category_name,
            ),
        )
        canvas.bind(
            "<Leave>",
            self.safe_callback(lambda event: self.schedule_clear_list(), "canvas leave:%s" % category_name),
        )
        wheel_handler = lambda event, list_canvas=canvas: wheel_scroll(event, list_canvas)
        canvas.bind("<MouseWheel>", wheel_handler)
        canvas.bind("<Button-4>", wheel_handler)
        canvas.bind("<Button-5>", wheel_handler)
        content.bind("<MouseWheel>", self.safe_callback(wheel_handler, "content wheel:%s" % category_name))
        content.bind("<Button-4>", self.safe_callback(wheel_handler, "content wheel4:%s" % category_name))
        content.bind("<Button-5>", self.safe_callback(wheel_handler, "content wheel5:%s" % category_name))
        content.wheel_handler = wheel_handler

        shortcuts = self.category_shortcuts.get(category_name, [])
        if not shortcuts:
            self.add_message(content, "No shortcuts")
            return frame

        for label, path in shortcuts:
            self.add_shortcut(content, label, path)

        return frame

    def add_message(self, frame, text):
        message = tk.Label(
            frame,
            text=text,
            bg=LIST_BG,
            fg="#666666",
            anchor="w",
            font=self.list_font,
        )
        message.pack(fill=tk.X, padx=4, pady=4)

    def add_shortcut(self, frame, label, path):
        row = tk.Frame(
            frame,
            bg=LIST_BG,
            height=self.list_item_size,
        )
        row.pack(fill=tk.X)
        row.pack_propagate(False)

        icon = self.load_shortcut_icon(path)
        if icon:
            icon_label = tk.Label(row, image=icon, bg=LIST_BG, bd=0, width=self.list_icon_slot_width)
            icon_label.image = icon
        else:
            icon_label = tk.Label(row, text="", bg=LIST_BG, bd=0, width=self.list_icon_slot_width)
        icon_label.pack(side=tk.LEFT)

        text_label = tk.Label(
            row,
            text=label,
            bg=LIST_BG,
            fg="#000000",
            anchor="w",
            height=1,
            font=self.list_font,
        )
        text_label.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        widgets = (row, icon_label, text_label)

        def select(event, parts=widgets):
            self.cancel_clear_list()
            for widget in parts:
                widget.configure(bg=SELECT_BG)
            text_label.configure(fg="#ffffff")

        def unselect(event, parts=widgets):
            for widget in parts:
                widget.configure(bg=LIST_BG)
            text_label.configure(fg="#000000")
            self.schedule_clear_list()

        for widget in widgets:
            widget.bind(
                "<Enter>",
                self.safe_callback(select, "shortcut enter:%s" % os.path.basename(path)),
            )
            widget.bind(
                "<Leave>",
                self.safe_callback(unselect, "shortcut leave:%s" % os.path.basename(path)),
            )
            widget.bind(
                "<Button-1>",
                self.safe_callback(lambda event, shortcut=path: launch_shortcut(shortcut), "shortcut click:%s" % os.path.basename(path)),
            )
            widget.bind("<MouseWheel>", self.safe_callback(frame.wheel_handler, "shortcut wheel"))
            widget.bind("<Button-4>", self.safe_callback(frame.wheel_handler, "shortcut wheel4"))
            widget.bind("<Button-5>", self.safe_callback(frame.wheel_handler, "shortcut wheel5"))

    def clear_list(self):
        if self.active_list:
            self.active_list.place_forget()
            self.active_list = None
            self.active_category = None

    def schedule_clear_list(self):
        self.cancel_clear_list()
        self.clear_after_id = self.root.after(250, self.clear_list_if_pointer_outside)

    def cancel_clear_list(self):
        if self.clear_after_id:
            try:
                self.root.after_cancel(self.clear_after_id)
            except Exception:
                pass
            self.clear_after_id = None

    def pointer_inside_widget(self, widget, x, y):
        if not widget:
            return False

        try:
            left = widget.winfo_rootx()
            top = widget.winfo_rooty()
            right = left + widget.winfo_width()
            bottom = top + widget.winfo_height()
            return left <= x <= right and top <= y <= bottom
        except Exception:
            return False

    def clear_list_if_pointer_outside(self):
        self.clear_after_id = None
        x = self.root.winfo_pointerx()
        y = self.root.winfo_pointery()

        if self.pointer_inside_widget(self.category_bar, x, y):
            return
        if self.pointer_inside_widget(self.active_list, x, y):
            return

        self.clear_list()

    def show(self):
        try:
            if not self.shutting_down:
                self.root.deiconify()
                self.root.lift()
        except Exception:
            log_exception("show failed")

    def hide(self):
        try:
            if not self.shutting_down:
                self.clear_list()
                self.root.withdraw()
        except Exception:
            log_exception("hide failed")

    def is_visible(self):
        try:
            return str(self.root.state()) != "withdrawn"
        except Exception:
            log_exception("is_visible failed")
            return False

    def toggle(self):
        try:
            if self.is_visible():
                self.hide()
            else:
                self.show()
        except Exception:
            log_exception("toggle failed")

    def queue_tray_action(self, action):
        try:
            if not self.shutting_down:
                self.tray_actions.append(action)
        except Exception:
            log_exception("queue tray action failed action=%s" % action)

    def process_tray_actions(self):
        try:
            while self.tray_actions and not self.shutting_down:
                action = self.tray_actions.pop(0)

                if action == "toggle":
                    self.toggle()
                elif action == "menu":
                    self.tray.show_menu()
                elif action == "exit":
                    self.exit()
        except Exception:
            log_exception("process tray actions failed")

    def exit(self):
        try:
            self.shutting_down = True
            self.tray.remove()
            self.root.destroy()
            try:
                pythoncom.CoUninitialize()
                log("pythoncom CoUninitialize ok")
            except Exception:
                pass
        except Exception:
            log_exception("exit failed")

    def run(self):
        self.tray.create()
        self.pump_win32_messages()
        self.root.mainloop()

    def pump_win32_messages(self):
        if self.shutting_down:
            return

        if pythoncom:
            try:
                pythoncom.PumpWaitingMessages()
            except Exception:
                log_exception("pythoncom PumpWaitingMessages failed")

        self.process_tray_actions()
        self.root.after(100, self.pump_win32_messages)

    def report_callback_exception(self, exc_type, exc_value, exc_traceback):
        log("tk callback exception follows")
        try:
            traceback.print_exception(exc_type, exc_value, exc_traceback)
        except Exception:
            pass


if __name__ == "__main__":
    try:
        app = LauncherApp()
        app.run()
    except Exception:
        log_exception("fatal error")
        # Do not re-raise; log and exit cleanly to avoid an unhandled crash dialog.
        try:
            sys.exit(1)
        except Exception:
            pass
