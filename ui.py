"""
Rich-based terminal UI for ASCII Art Converter.

Provides interactive menus, settings panels, file selection, and
charset previews — all styled with Rich panels and tables.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.columns import Columns
from rich.align import Align
from rich import box

from charsets import get_all_charsets_info, list_charsets, get_charset


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tiff", ".tif"}
VIDEO_EXTS = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv"}

COLOR_MODES = {
    "none": "No color (monochrome)",
    "256": "ANSI 256-color palette",
    "truecolor": "24-bit True Color (modern terminals)",
}

GRADIENT_STYLES = [
    "bold rgb(199,125,255)",   # lavender
    "bold rgb(150,100,255)",   # purple
    "bold rgb(100,140,255)",   # blue
    "bold rgb(80,200,255)",    # cyan
    "bold rgb(100,255,218)",   # mint
]


# ---------------------------------------------------------------------------
# UI class
# ---------------------------------------------------------------------------

class TerminalUI:
    """Interactive terminal interface powered by Rich."""

    def __init__(self, console: Console | None = None):
        self.console = console or Console()

    # ---- main menu ----

    def main_menu(self) -> str:
        """Display the main menu and return the user's choice key."""
        items = [
            ("1", "[IMG]  Convert Image", "Transform a photo into ASCII art"),
            ("2", "[VID]  Play Video", "Stream a video as live ASCII art"),
            ("3", "[#]  Preview Charsets", "Browse all available character sets"),
            ("4", "[@]  Settings", "Configure width, colors, and more"),
            ("5", "[X]  Exit", "Quit the application"),
        ]

        table = Table(
            show_header=False,
            box=None,
            padding=(0, 2),
            expand=True,
        )
        table.add_column(style="bold bright_cyan", width=4)
        table.add_column(style="bold white", min_width=24)
        table.add_column(style="dim")

        for key, label, desc in items:
            table.add_row(f"[{key}]", label, desc)

        panel = Panel(
            table,
            title="[bold bright_white]✦ Main Menu ✦[/]",
            border_style="bright_cyan",
            box=box.DOUBLE_EDGE,
            padding=(1, 2),
        )
        self.console.print()
        self.console.print(panel)

        choice = Prompt.ask(
            "[bold bright_cyan]❯[/] Select an option",
            choices=["1", "2", "3", "4", "5"],
            default="1",
        )
        return choice

    # ---- file selection ----

    def select_file(self, mode: str = "image") -> str | None:
        """Prompt the user to select a file.

        First attempts a native OS file dialog (tkinter), then falls
        back to an interactive Rich-based terminal file browser.

        Parameters
        ----------
        mode : str
            ``"image"`` or ``"video"`` — affects dialog file filters.

        Returns
        -------
        str or None
            Absolute path to the selected file, or *None* if cancelled.
        """
        self.console.print()

        # Attempt native file dialog
        try:
            import tkinter as tk
            from tkinter import filedialog

            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)

            if mode == "image":
                title = "Select an Image"
                ftypes = [
                    ("Images", "*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tiff"),
                    ("All files", "*.*"),
                ]
            else:
                title = "Select a Video"
                ftypes = [
                    ("Videos", "*.mp4 *.avi *.mkv *.mov *.webm *.flv *.wmv"),
                    ("All files", "*.*"),
                ]

            path = filedialog.askopenfilename(title=title, filetypes=ftypes)
            root.destroy()

            if path:
                self.console.print(f"  [dim]Selected:[/] [bold]{path}[/]")
                return path
            self.console.print("  [yellow]No file selected.[/]")
            return None

        except Exception:
            # tkinter not available (common on Linux without python3-tk)
            pass

        # Fallback: Rich-based terminal file browser
        return self._terminal_file_browser(mode)

    # ---- terminal file browser (tkinter fallback) ----

    def _terminal_file_browser(self, mode: str) -> str | None:
        """Interactive directory browser rendered with Rich panels.

        Allows the user to navigate directories and select a file
        entirely within the terminal — no tkinter required.
        """
        valid_exts = IMAGE_EXTS if mode == "image" else VIDEO_EXTS
        cwd = Path.cwd()

        self.console.print(
            "  [dim]Tip: Type a number to select, '..' to go up, "
            "or paste a full path anytime.[/]"
        )

        while True:
            self.console.print()

            # Gather directory contents
            try:
                entries = sorted(cwd.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except PermissionError:
                self.console.print(f"  [bold red]Permission denied:[/] {cwd}")
                cwd = cwd.parent
                continue

            dirs = [e for e in entries if e.is_dir() and not e.name.startswith(".")]
            files = [
                e for e in entries
                if e.is_file() and e.suffix.lower() in valid_exts
            ]

            table = Table(
                show_header=True,
                header_style="bold bright_cyan",
                box=box.ROUNDED,
                padding=(0, 1),
                expand=True,
            )
            table.add_column("#", width=5, justify="center")
            table.add_column("Name", min_width=30)
            table.add_column("Size", width=10, justify="right")

            idx = 1
            index_map: dict[int, Path] = {}

            # Parent directory entry
            table.add_row(
                "..",
                Text("[DIR] .. (parent directory)", style="bold yellow"),
                "",
            )

            # Directories
            for d in dirs:
                table.add_row(
                    str(idx),
                    Text(f"[DIR] {d.name}/", style="bold bright_blue"),
                    "",
                )
                index_map[idx] = d
                idx += 1

            # Matching files
            for f in files:
                size = f.stat().st_size
                if size >= 1_048_576:
                    sz = f"{size / 1_048_576:.1f} MB"
                elif size >= 1024:
                    sz = f"{size / 1024:.1f} KB"
                else:
                    sz = f"{size} B"
                icon = "[IMG]" if mode == "image" else "[VID]"
                table.add_row(
                    str(idx),
                    Text(f"{icon} {f.name}", style="bold white"),
                    Text(sz, style="dim"),
                )
                index_map[idx] = f
                idx += 1

            panel = Panel(
                table,
                title=f"[bold bright_white]DIR: {cwd}[/]",
                subtitle=f"[dim]{len(dirs)} dirs, {len(files)} files[/]",
                border_style="bright_cyan",
                box=box.DOUBLE_EDGE,
            )
            self.console.print(panel)

            raw = Prompt.ask(
                "[bold bright_cyan]❯[/] Select (#), '..' to go up, path, or 'q' to cancel"
            ).strip().strip('"').strip("'")

            if raw.lower() == "q":
                return None
            if raw == "..":
                cwd = cwd.parent
                continue

            # Direct path input
            if os.path.isfile(raw):
                self.console.print(f"  [dim]Selected:[/] [bold]{raw}[/]")
                return os.path.abspath(raw)
            if os.path.isdir(raw):
                cwd = Path(raw)
                continue

            # Numeric selection
            try:
                choice = int(raw)
            except ValueError:
                # Try as path relative to cwd
                candidate = cwd / raw
                if candidate.is_file():
                    self.console.print(
                        f"  [dim]Selected:[/] [bold]{candidate}[/]"
                    )
                    return str(candidate)
                self.console.print("  [yellow]Invalid input.[/]")
                continue

            selected = index_map.get(choice)
            if selected is None:
                self.console.print("  [yellow]Invalid number.[/]")
                continue

            if selected.is_dir():
                cwd = selected
            else:
                self.console.print(
                    f"  [dim]Selected:[/] [bold]{selected}[/]"
                )
                return str(selected)

    # ---- settings panel ----

    def settings_panel(self, settings: dict) -> dict:
        """Display the current settings and let the user change them.

        *settings* is modified **in place** and also returned.
        """
        while True:
            self.console.print()
            table = Table(
                show_header=True,
                header_style="bold bright_cyan",
                box=box.SIMPLE_HEAVY,
                expand=True,
            )
            table.add_column("#", width=4, justify="center")
            table.add_column("Setting", min_width=18)
            table.add_column("Value", min_width=20)
            table.add_column("Description", style="dim")

            rows = [
                ("1", "Width", str(settings["width"]), "Output width in columns"),
                ("2", "Charset", settings["charset"], f"Character set ({len(list_charsets())} available)"),
                ("3", "Color Mode", settings["color_mode"], COLOR_MODES.get(settings["color_mode"], "")),
                ("4", "Invert", "Yes" if settings["invert"] else "No", "Swap light ↔ dark"),
                ("5", "Edge Detect", "Yes" if settings["edge_detect"] else "No", "Sobel edge filter (sketch effect)"),
                ("6", "Braille HD", "Yes" if settings["braille"] else "No", "Ultra-high-res Braille dot-matrix"),
            ]
            for r in rows:
                table.add_row(*r)

            panel = Panel(
                table,
                title="[bold bright_white]✦ Settings ✦[/]",
                border_style="bright_yellow",
                box=box.DOUBLE_EDGE,
                padding=(0, 1),
            )
            self.console.print(panel)

            choice = Prompt.ask(
                "[bold bright_yellow]❯[/] Edit setting (1-6) or [bold]0[/] to go back",
                choices=["0", "1", "2", "3", "4", "5", "6"],
                default="0",
            )

            if choice == "0":
                break
            elif choice == "1":
                settings["width"] = IntPrompt.ask(
                    "  Width", default=settings["width"]
                )
            elif choice == "2":
                settings["charset"] = self._choose_charset(settings["charset"])
            elif choice == "3":
                settings["color_mode"] = self._choose_color_mode(settings["color_mode"])
            elif choice == "4":
                settings["invert"] = not settings["invert"]
                self.console.print(
                    f"  Invert → [bold]{'On' if settings['invert'] else 'Off'}[/]"
                )
            elif choice == "5":
                settings["edge_detect"] = not settings["edge_detect"]
                self.console.print(
                    f"  Edge Detect → [bold]{'On' if settings['edge_detect'] else 'Off'}[/]"
                )
            elif choice == "6":
                settings["braille"] = not settings["braille"]
                self.console.print(
                    f"  Braille HD → [bold]{'On' if settings['braille'] else 'Off'}[/]"
                )

        return settings

    # ---- charset picker ----

    def _choose_charset(self, current: str) -> str:
        """Show available charsets and let the user pick one."""
        self.console.print()
        infos = get_all_charsets_info()

        table = Table(
            show_header=True,
            header_style="bold bright_magenta",
            box=box.ROUNDED,
            padding=(0, 1),
        )
        table.add_column("#", width=4, justify="center")
        table.add_column("Name", min_width=18)
        table.add_column("Preview", min_width=16)
        table.add_column("Levels", justify="center", width=7)
        table.add_column("Description", style="dim")

        for i, info in enumerate(infos, 1):
            marker = " ◄" if info["key"] == current else ""
            style = "bold bright_green" if info["key"] == current else ""
            table.add_row(
                str(i),
                Text(info["name"] + marker, style=style),
                info["preview"][:20],
                str(info["levels"]),
                info["description"],
            )

        panel = Panel(
            table,
            title="[bold bright_white]✦ Character Sets ✦[/]",
            border_style="bright_magenta",
            box=box.DOUBLE_EDGE,
        )
        self.console.print(panel)

        idx = IntPrompt.ask(
            f"[bold bright_magenta]❯[/] Pick a charset (1-{len(infos)})",
            default=next(
                (i for i, info in enumerate(infos, 1) if info["key"] == current),
                1,
            ),
        )
        idx = max(1, min(idx, len(infos)))
        chosen = infos[idx - 1]["key"]
        self.console.print(f"  Charset → [bold]{infos[idx - 1]['name']}[/]")
        return chosen

    # ---- color mode picker ----

    def _choose_color_mode(self, current: str) -> str:
        """Show color mode options and return the selected key."""
        self.console.print()
        modes = list(COLOR_MODES.items())

        for i, (key, desc) in enumerate(modes, 1):
            marker = " ◄" if key == current else ""
            self.console.print(f"  [bold bright_cyan][{i}][/]  {key}{marker}  [dim]{desc}[/]")

        idx = IntPrompt.ask(
            f"[bold bright_cyan]❯[/] Pick color mode (1-{len(modes)})",
            default=next(
                (i for i, (k, _) in enumerate(modes, 1) if k == current),
                1,
            ),
        )
        idx = max(1, min(idx, len(modes)))
        chosen = modes[idx - 1][0]
        self.console.print(f"  Color mode → [bold]{chosen}[/]")
        return chosen

    # ---- charset preview ----

    def show_charset_preview(self) -> None:
        """Display a detailed preview of every charset."""
        self.console.print()
        infos = get_all_charsets_info()

        for i, info in enumerate(infos):
            frac = i / max(len(infos) - 1, 1)
            style_idx = int(frac * (len(GRADIENT_STYLES) - 1))
            style = GRADIENT_STYLES[style_idx]

            chars = info["preview"]
            bar = ""
            for j, ch in enumerate(chars):
                gray = int(j / max(len(chars) - 1, 1) * 200 + 55)
                bar += f"[rgb({gray},{gray},{gray})]{ch}[/]"

            panel = Panel(
                f"  {bar}\n\n  [dim]{info['description']}[/]\n  [dim]Levels: {info['levels']}[/]",
                title=f"[{style}]{info['name']}[/]",
                border_style=style.replace("bold ", ""),
                box=box.ROUNDED,
                width=60,
            )
            self.console.print(panel)

    # ---- result display ----

    def display_result(self, text: str, title: str = "Result") -> None:
        """Print the converted ASCII art inside a bordered panel."""
        self.console.print()
        
        # Parse raw ANSI escape codes into Rich Text so they don't break panel layout
        rich_text = Text.from_ansi(text)
        
        self.console.print(
            Panel(
                rich_text,
                title=f"[bold bright_white]✦ {title} ✦[/]",
                border_style="bright_green",
                box=box.DOUBLE_EDGE,
                padding=(0, 1),
            )
        )

    # ---- save dialog ----

    def save_dialog(self) -> tuple[str | None, str | None]:
        """Ask the user whether / how to save the result.

        Returns
        -------
        (format, path) or (None, None)
            *format* is ``"txt"``, ``"html"``, or ``"png"``.
        """
        self.console.print()
        if not Confirm.ask("[bold bright_yellow]❯[/] Save the result?", default=False):
            return None, None

        self.console.print("  [bold bright_cyan][1][/]  .txt   [dim]Plain text[/]")
        self.console.print("  [bold bright_cyan][2][/]  .html  [dim]Colored HTML[/]")
        self.console.print("  [bold bright_cyan][3][/]  .png   [dim]Rendered image[/]")

        fmt_choice = Prompt.ask(
            "[bold bright_cyan]❯[/] Format",
            choices=["1", "2", "3"],
            default="1",
        )
        fmt_map = {"1": "txt", "2": "html", "3": "png"}
        fmt = fmt_map[fmt_choice]

        default_name = f"ascii_art.{fmt}"
        path = Prompt.ask("[bold bright_cyan]❯[/] File name", default=default_name)
        
        # Auto-append extension if missing
        if not os.path.splitext(path)[1]:
            path += f".{fmt}"

        return fmt, os.path.abspath(path)

    # ---- simple info display ----

    def info(self, message: str, style: str = "dim") -> None:
        self.console.print(f"  [{style}]{message}[/]")

    def success(self, message: str) -> None:
        self.console.print(f"  [bold bright_green]✔[/] {message}")

    def error(self, message: str) -> None:
        self.console.print(f"  [bold red]✘[/] {message}")
