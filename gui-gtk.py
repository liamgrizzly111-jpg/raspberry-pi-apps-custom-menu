#!/usr/bin/env python3
"""A GTK4 front end for Pi-Apps. Keeps Pi-Apps' own preload and manage scripts."""
import os
import subprocess
import threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib, Gdk, Pango

ROOT = Path.home() / "pi-apps"
PRELOAD = ROOT / "preload"
MANAGE = ROOT / "manage"

CSS = b"""
window { background: #10131c; color: #edf1ff; }
headerbar { background: #171c29; color: #edf1ff; border: 0; }
.sidebar { background: #151a26; }
.sidebar button { background: transparent; color: #b8c2d9; border-radius: 12px; padding: 10px 14px; text-align: left; }
.sidebar button:hover, .sidebar button.active { background: #27344d; color: #ffffff; }
.app-card { background: #1a2130; border: 1px solid #2b3549; border-radius: 16px; padding: 14px; }
.app-card:hover { background: #222d41; border-color: #647eaf; }
.app-name { color: #f3f6ff; font-weight: 700; }
.muted { color: #aab6ce; }
.pill { background: #263650; color: #c8dcff; border-radius: 999px; padding: 4px 9px; }
button.suggested-action { background: #536fe3; color: white; border-radius: 10px; }
button.destructive-action { background: #8c3c4a; color: white; border-radius: 10px; }
entry { background: #202a3b; color: white; border: 1px solid #35445e; border-radius: 12px; }
textview, textview text { background: #151b28; color: #e7ecf8; }
"""

def run_preload(prefix=""):
    result = subprocess.run(
        [str(PRELOAD), "yad", prefix],
        cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        check=True
    )
    lines = result.stdout.splitlines()
    rows = []
    # Pi-Apps YAD output is five lines per item:
    # icon, display name, app/category path, tooltip, text colour.
    for i in range(0, len(lines) - 4, 5):
        icon, name, path, tooltip, colour = lines[i:i+5]
        if not name.strip() or not path.strip():
            continue
        rows.append({
            "icon": icon, "name": name, "path": path,
            "tooltip": tooltip, "colour": colour
        })
    return rows

def status_for(app):
    f = ROOT / "data" / "status" / app
    try:
        return f.read_text(errors="replace").strip().splitlines()[0].lower()
    except (OSError, IndexError):
        return "uninstalled"

class PiAppsGtk(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.piapps.GtkFrontEnd",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.prefix = ""
        self.rows = []
        self.window = None
        self.grid = None
        self.search = None
        self.heading = None
        self.status_label = None
        self.current_items = []

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.build_ui()
        self.load_category("")

    def build_ui(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("Pi-Apps")
        self.window.set_default_size(1080, 720)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.window.set_child(outer)

        header = Gtk.HeaderBar()
        title = Gtk.Label(label="Pi-Apps")
        title.add_css_class("title")
        header.set_title_widget(title)
        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text("Search apps…")
        self.search.set_size_request(260, -1)
        self.search.connect("search-changed", self.on_search)
        header.pack_end(self.search)
        outer.append(header)

        body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        outer.append(body)

        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        sidebar.set_size_request(205, -1)
        sidebar.add_css_class("sidebar")
        sidebar.set_margin_top(16)
        sidebar.set_margin_bottom(16)
        sidebar.set_margin_start(12)
        sidebar.set_margin_end(12)
        body.append(sidebar)

        for label, prefix in [
            ("⌂   Home", ""),
            ("▦   All Apps", "All Apps"),
            ("◉   Installed", "Installed"),
            ("🎮   Games", "Games"),
            ("◉   Internet", "Internet"),
            ("♫   Multimedia", "Multimedia"),
            ("⌘   Programming", "Programming"),
            ("⚙   System Management", "System Management"),
            ("▤   Tools", "Tools"),
            ("✦   Appearance", "Appearance"),
        ]:
            b = Gtk.Button(label=label)
            b.set_halign(Gtk.Align.FILL)
            b.connect("clicked", lambda _b, p=prefix: self.load_category(p))
            sidebar.append(b)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        content.set_hexpand(True)
        content.set_margin_top(24)
        content.set_margin_start(18)
        content.set_margin_end(22)
        content.set_margin_bottom(18)
        body.append(content)

        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        content.append(top)
        self.heading = Gtk.Label(label="Discover apps")
        self.heading.add_css_class("title-1")
        self.heading.set_halign(Gtk.Align.START)
        top.append(self.heading)
        self.status_label = Gtk.Label(label="Open-source apps for your Raspberry Pi")
        self.status_label.add_css_class("muted")
        self.status_label.set_halign(Gtk.Align.END)
        self.status_label.set_hexpand(True)
        top.append(self.status_label)

        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        content.append(scroller)

        self.grid = Gtk.Grid()
        self.grid.set_column_spacing(14)
        self.grid.set_row_spacing(14)
        self.grid.set_column_homogeneous(True)
        self.grid.set_valign(Gtk.Align.START)
        scroller.set_child(self.grid)

        self.window.present()

    def load_category(self, prefix):
        self.prefix = prefix
        self.heading.set_text(prefix if prefix else "Discover apps")
        self.status_label.set_text("Loading app catalogue…")
        self.search.set_text("")
        self.clear_grid()
        try:
            self.rows = run_preload(prefix)
        except Exception as exc:
            self.show_error("Couldn't load Pi-Apps catalogue", str(exc))
            return
        self.current_items = self.rows
        self.render_items(self.rows)
        self.status_label.set_text(f"{len(self.rows)} items")

    def clear_grid(self):
        child = self.grid.get_first_child()
        while child is not None:
            following = child.get_next_sibling()
            self.grid.remove(child)
            child = following

    def render_items(self, items):
        self.clear_grid()
        for index, item in enumerate(items):
            card = Gtk.Button()
            card.add_css_class("app-card")
            card.set_hexpand(True)
            card.set_halign(Gtk.Align.FILL)
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            card.set_child(box)

            icon_path = Path(item["icon"])
            if icon_path.is_file():
                image = Gtk.Image.new_from_file(str(icon_path))
                image.set_pixel_size(48)
            else:
                image = Gtk.Image.new_from_icon_name("application-x-executable")
                image.set_pixel_size(48)
            box.append(image)

            text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            text_box.set_hexpand(True)
            text_box.set_halign(Gtk.Align.START)
            box.append(text_box)

            name = Gtk.Label(label=item["name"])
            name.add_css_class("app-name")
            name.set_halign(Gtk.Align.START)
            name.set_ellipsize(Pango.EllipsizeMode.END)
            text_box.append(name)

            desc = Gtk.Label(label=item["tooltip"])
            desc.add_css_class("muted")
            desc.set_halign(Gtk.Align.START)
            desc.set_wrap(True)
            desc.set_xalign(0)
            desc.set_max_width_chars(42)
            text_box.append(desc)

            card.connect("clicked", self.on_item_clicked, item)
            self.grid.attach(card, index % 2, index // 2, 1, 1)

    def on_item_clicked(self, _button, item):
        path = item["path"]
        if path.endswith("/"):
            if path in ("Search/",):
                return
            if path == "Back/":
                parent = self.prefix.rsplit("/", 1)[0] if "/" in self.prefix else ""
                self.load_category(parent)
            else:
                self.load_category(path.rstrip("/"))
            return
        app = Path(path).name
        self.show_details(app)

    def show_details(self, app):
        app_dir = ROOT / "apps" / app
        desc_file = app_dir / "description"
        try:
            description = desc_file.read_text(errors="replace").strip()
        except OSError:
            description = "Description unavailable."
        status = status_for(app)

        dialog = Gtk.Dialog(title=app, transient_for=self.window, modal=True)
        dialog.set_default_size(560, 430)
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        action_label = "Uninstall" if status == "installed" else "Install"
        action_response = 1001
        action_button = dialog.add_button(action_label, action_response)
        action_button.add_css_class("destructive-action" if status == "installed" else "suggested-action")
        area = dialog.get_content_area()
        area.set_spacing(12)
        area.set_margin_top(18)
        area.set_margin_bottom(18)
        area.set_margin_start(20)
        area.set_margin_end(20)

        status_label = Gtk.Label(label=f"Status: {status.capitalize()}")
        status_label.set_halign(Gtk.Align.START)
        status_label.add_css_class("pill")
        area.append(status_label)

        view = Gtk.TextView()
        view.set_editable(False)
        view.set_cursor_visible(False)
        view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        view.get_buffer().set_text(description)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        scroller.set_child(view)
        area.append(scroller)

        def response(_dialog, response_id):
            if response_id == action_response:
                operation = "uninstall" if status == "installed" else "install"
                dialog.hide()
                self.run_manage(app, operation)
            else:
                dialog.destroy()
        dialog.connect("response", response)
        dialog.present()

    def run_manage(self, app, operation):
        dialog = Gtk.Dialog(title=f"{operation.title()}ing {app}", transient_for=self.window, modal=True)
        dialog.set_default_size(620, 380)
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        area = dialog.get_content_area()
        area.set_margin_top(12)
        area.set_margin_bottom(12)
        area.set_margin_start(12)
        area.set_margin_end(12)
        label = Gtk.Label(label=f"Pi-Apps is running: {operation} {app}")
        label.set_halign(Gtk.Align.START)
        area.append(label)
        output = Gtk.TextView()
        output.set_editable(False)
        output.set_monospace(True)
        buffer = output.get_buffer()
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_child(output)
        area.append(scroll)
        dialog.connect("response", lambda d, _r: d.destroy())
        dialog.present()

        def worker():
            try:
                proc = subprocess.Popen(
                    [str(MANAGE), operation, app], cwd=ROOT,
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, bufsize=1
                )
                for line in proc.stdout:
                    GLib.idle_add(self.append_log, buffer, line)
                code = proc.wait()
                message = f"\\nFinished with exit code {code}.\\n"
            except Exception as exc:
                code = 1
                message = f"\\nError: {exc}\\n"
            GLib.idle_add(self.append_log, buffer, message)
            GLib.idle_add(self.finish_manage, app, code)
        threading.Thread(target=worker, daemon=True).start()

    @staticmethod
    def append_log(buffer, line):
        end = buffer.get_end_iter()
        buffer.insert(end, line)
        return False

    def finish_manage(self, app, code):
        if code == 0:
            self.status_label.set_text(f"{app}: operation completed")
        else:
            self.status_label.set_text(f"{app}: operation failed — see log")
        # Refresh visible list so install status is reflected.
        self.load_category(self.prefix)
        return False

    def on_search(self, entry):
        query = entry.get_text().strip().casefold()
        if not query:
            self.render_items(self.current_items)
            return
        matches = [
            item for item in self.current_items
            if query in item["name"].casefold()
            or query in item["tooltip"].casefold()
        ]
        self.render_items(matches)
        self.status_label.set_text(f"{len(matches)} matches")

    def show_error(self, title, message):
        dialog = Gtk.MessageDialog(
            transient_for=self.window, modal=True,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE, text=title
        )
        dialog.set_secondary_text(message)
        dialog.connect("response", lambda d, _r: d.destroy())
        dialog.present()

if __name__ == "__main__":
    if not ROOT.is_dir() or not PRELOAD.is_file() or not MANAGE.is_file():
        raise SystemExit("Pi-Apps was not found in ~/pi-apps. Clone/install it first.")
    PiAppsGtk().run()
