# PyForge

PyForge is a desktop Python IDE built with PyQt6. It combines a project file explorer, multi-tab editor, Python execution, package tools, Git integration, and workspace recovery in one app.

[![Download PyForge v1.2.0](https://img.shields.io/badge/Download-PyForge.exe-2ea043?logo=windows&logoColor=white)](https://github.com/pixel11542/PyForge/releases/download/v1.2.0/PyForge.exe)

<img width="1916" height="1198" alt="PyForge IDE Preview" src="https://github.com/user-attachments/assets/c2ba25fa-19f5-4fc3-95cc-fd08254a70c6" />

## Features

- Project browser with project creation, file creation, file import, and image previews
- Project-scoped editor tabs and active file highlighting in the file tree
- Side-by-side editing with **View > Split Editor Right**
- Python syntax highlighting, autocomplete when Jedi is available, and Ruff diagnostics
- Run Python files with project-relative imports and file paths
- Integrated command panel, Python interpreter selector, and package manager
- Git status, commit, remote, and repository tools
- Autosave for saved files and recovery drafts for workspace restoration
- Session restore for open tabs, cursor positions, scroll positions, expanded folders, and split layout
- Customizable theme and editor settings, saved between launches
- GitHub release checks and a built-in Windows executable updater
- Start Menu shortcut support and optional Desktop shortcut
- Feedback form with optional system details and offline saving

## Quick Start (Windows)

1. Download `PyForge.exe` using the button above, or open the latest release on [GitHub Releases](https://github.com/pixel11542/PyForge/releases).
2. Run `PyForge.exe`.
3. Choose **File > New Project...** to create a project, or open an existing project folder from the Projects panel.
4. Select a Python interpreter in the toolbar.
5. Open a Python file and click **Run**.

New projects are created in `Documents/PyForge` by default. Change this location in **Settings**.

## Run from Source

Use Python 3.10 or newer, then install the required packages:

```powershell
python -m pip install PyQt6 PyQt6-QScintilla jedi
```

Run the IDE from the project folder:

```powershell
python editor.py
```

Jedi autocomplete is optional. Install Ruff separately to enable lint diagnostics:

```powershell
python -m pip install ruff
```

## Feedback

Choose **Help > Feedback...** to send a bug report, feature request, UI/UX note, or general feedback. Contact details and system information are optional.

If PyForge cannot connect, it saves the feedback locally to `Documents/PyForge/unsent_feedback.jsonl`.

## License

See [LICENSE](LICENSE).
