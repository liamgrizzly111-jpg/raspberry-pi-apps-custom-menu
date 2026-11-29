# Pi-Apps Custom GTK

### A custom Raspberry Pi application manager

A custom GTK 4 graphical front end for Pi-Apps, designed and developed for Raspberry Pi OS.

The project provides a modern desktop interface while retaining Pi-Apps' existing application catalogue and installation scripts.

---

## Features

### Custom GTK 4 interface
- Dark modern interface.
- Custom CSS styling.
- Sidebar navigation.
- Application cards.
- Search bar.
- Application descriptions.
- Application status indicators.

### Application management
- Browse the Pi-Apps catalogue.
- Browse application categories.
- Search application names and descriptions.
- View application descriptions.
- Check installation status.
- Install applications.
- Uninstall applications.
- View installation output.
- Refresh the catalogue after installation.

### Original Pi-Apps integration

The GTK interface uses the existing Pi-Apps files rather than creating a separate application database.

| Component | Purpose |
|---|---|
| `preload` | Generates the application catalogue |
| `manage` | Handles installation and removal |
| `apps/` | Contains application definitions |
| `apps/*/description` | Application descriptions |
| `data/status/` | Installation status information |
| `api` | Pi-Apps management API |

### Window snapping

Window snapping was explored separately using Labwc, the Raspberry Pi desktop's window compositor.

Development included:
- Labwc window-manager configuration.
- Investigating snapping configuration.
- Testing snapping ranges.
- Investigating snap overlays.
- Testing top-edge window maximisation.
- Reloading Labwc configuration.

**Window snapping status:** Experimental. The attempted Labwc configuration generated errors, so a working snapping configuration has not yet been confirmed.

The snapping functionality is managed by Labwc, not by the Pi-Apps GTK interface.

---

# Installation Guide

## 1. Requirements

- Raspberry Pi OS.
- Python 3.
- GTK 4.
- PyGObject.
- An existing Pi-Apps installation.

## 2. Install dependencies

Open a terminal and run:

```bash
sudo apt update
sudo apt install python3 python3-gi gir1.2-gtk-4.0
```

## 3. Install Pi-Apps

If Pi-Apps is not already installed, install it using its official installation instructions:

https://github.com/Botspot/pi-apps

The expected installation directory is:

```text
/home/liam/pi-apps/
```

The application expects the following files:

```text
pi-apps/
├── preload
├── manage
├── api
├── apps/
├── data/
└── gui-gtk.py
```

## 4. Install the custom GUI

Place `gui-gtk.py` inside the Pi-Apps directory:

```bash
cp gui-gtk.py ~/pi-apps/gui-gtk.py
```

Make it executable:

```bash
chmod +x ~/pi-apps/gui-gtk.py
```

## 5. Launch the application

Run:

```bash
python3 ~/pi-apps/gui-gtk.py
```

The custom Pi-Apps GTK interface should open.

---

# Desktop Application Launcher

You can also launch the application from the Raspberry Pi application menu.

## 1. Create a launcher directory

```bash
mkdir -p ~/.local/bin
mkdir -p ~/.local/share/applications
```

## 2. Create the launcher

```bash
nano ~/.local/bin/pi-apps
```

Insert:

```bash
#!/bin/sh
exec python3 "$HOME/pi-apps/gui-gtk.py"
```

Save and exit.

Make it executable:

```bash
chmod +x ~/.local/bin/pi-apps
```

## 3. Create a desktop entry

```bash
nano ~/.local/share/applications/pi-apps-custom.desktop
```

Insert:

```ini
[Desktop Entry]
Version=1.0
Type=Application
Name=Pi-Apps Custom
GenericName=Application Manager
Comment=Custom GTK application manager
Exec=/home/liam/.local/bin/pi-apps
Icon=applications-other
Terminal=false
Categories=System;PackageManager;
StartupNotify=true
```

Save and exit.

Refresh the application database:

```bash
update-desktop-database ~/.local/share/applications
```

The application should now appear in your desktop application menu.

---

# Window Snapping Development

Window snapping was investigated using Labwc.

### Environment

- Window manager: Labwc
- Labwc version: 0.20.2
- Display system: Wayland
- Configuration directory: `~/.config/labwc/`

### Configuration files

The main configuration file is:

```text
~/.config/labwc/rc.xml
```

Other configuration files are located in:

```text
~/.config/labwc/
```

### Configuration testing

The project explored:
- Snapping distance.
- Snap overlay delay.
- Top-edge maximisation.
- Labwc configuration reloads.

Configuration reload command:

```bash
labwc --reconfigure
```

When configuration errors occurred, restoring the previous `rc.xml` backup was recommended.

To inspect Labwc errors:

```bash
journalctl --user -b | grep -i labwc | tail -30
```

**Note:** A working snapping configuration still needs to be completed and tested.

---

# Project Structure

```text
pi-apps/
│
├── gui-gtk.py
├── preload
├── manage
├── api
│
├── apps/
│   ├── Application/
│   │   ├── description
│   │   └── icon-64.png
│   │
│   └── ...
│
└── data/
    └── status/
```

# Technologies

| Technology | Usage |
|---|---|
| Python 3 | Application programming |
| GTK 4 | Graphical interface |
| PyGObject | Python GTK bindings |
| GLib | GTK event handling |
| CSS | Interface styling |
| Labwc | Window management |
| Pi-Apps | Application catalogue and installation engine |

# Troubleshooting

### GUI does not open

Run:

```bash
python3 ~/pi-apps/gui-gtk.py
```

Check the error output.

### Missing GTK dependencies

```bash
sudo apt install python3-gi gir1.2-gtk-4.0
```

### Pi-Apps catalogue does not load

Check that these files exist:

```bash
ls ~/pi-apps/preload
ls ~/pi-apps/manage
```

### Window snapping configuration errors

Check the Labwc log:

```bash
journalctl --user -b | grep -i labwc | tail -30
```

Restore the previous working configuration if necessary.

---

# Development

This project is independently customised for Raspberry Pi OS.

The original Pi-Apps installation system is retained as the backend, while the GTK 4 application provides a custom graphical experience.

Contributions, suggestions and bug reports are welcome.

# Developer

Created by Liam.

**Project:** Pi-Apps Custom GTK  
**Platform:** Raspberry Pi OS  
**Interface:** GTK 4  
**Status:** Under development

---

*Custom software for the Raspberry Pi community.*
