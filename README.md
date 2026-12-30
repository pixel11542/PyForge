# PyForge

PyForge is a PyQt6 IDE for Python projects, with project-aware editing, an integrated terminal, package tools, Git support, and automatic workspace recovery.

[![Download PyForge v1.1.0](https://img.shields.io/badge/Download-PyForge.exe-2ea043?logo=windows&logoColor=white)](https://github.com/pixel11542/PyForge/releases/download/v1.1.0/PyForge.exe)

<img width="1916" height="1198" alt="PyForge IDE Preview" src="https://github.com/user-attachments/assets/c2ba25fa-19f5-4fc3-95cc-fd08254a70c6" />

## Features

- Project Files explorer and project switching
- Tabs scoped to the active project
- Split-screen editing with **View → Split Editor Right**
- Active file selection and scrolling in the Project Files tree
- Workspace recovery for drafts, open tabs, cursor and scroll positions, expanded folders, and split layout
- Persistent themes, editor font settings, tab width, autosave, auto-lint, and window size
- Syntax highlighting, autocomplete, and Ruff diagnostics
- Integrated Python terminal and package manager
- Git and GitHub tools
- GitHub release checking and frozen Windows self-updates
- Automatic Start Menu shortcut and optional Desktop shortcut
- Feedback form with optional system information and offline feedback saving

## Quick Start (Windows)

1. Download `PyForge.exe` using the button above.
2. Run `PyForge.exe`.
3. Choose **File → New Project...** to create a project, or open an existing folder from the Projects drawer.
4. Select a Python interpreter from the toolbar.
5. Open `main.py` or another project file and click **Run**.

Projects are created in `Documents/PyForge` by default. You can change the location in **Settings**.

## Feedback

Choose **Help → Feedback...** to send a bug report, feature request, UI/UX note, or general feedback. Contact details and system information are optional.

If PyForge cannot connect, it saves the feedback locally to `Documents/PyForge/unsent_feedback.jsonl`.
