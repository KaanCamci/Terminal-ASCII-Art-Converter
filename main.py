"""
ASCII Art Converter — main entry point.

Run interactively:
    python main.py

Or with CLI arguments:
    python main.py --file image.jpg --width 120 --charset blocks --color truecolor
"""

from __future__ import annotations

import argparse
import os
import sys

# Force UTF-8 output on Windows (must happen before Rich import)
if sys.platform == "win32":
    os.system("")  # triggers VT processing
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console

from banner import show_banner
from converter import AsciiConverter, AsciiResult, save_as_txt, save_as_html, save_as_png
from ui import TerminalUI, IMAGE_EXTS, VIDEO_EXTS
from video_player import VideoPlayer


# ---------------------------------------------------------------------------
# Default settings
# ---------------------------------------------------------------------------

DEFAULT_SETTINGS: dict = {
    "width": 100,
    "charset": "universal",
    "color_mode": "truecolor",
    "invert": False,
    "edge_detect": False,
    "braille": False,
}


# ---------------------------------------------------------------------------
# CLI mode
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ascii-art",
        description="Convert images and videos to ASCII art in the terminal.",
    )
    p.add_argument("--file", "-f", help="Path to image or video file")
    p.add_argument("--width", "-w", type=int, default=100,
                   help="Output width in columns (default: 100)")
    p.add_argument("--charset", "-c", default="universal",
                   help="Character set key (default: universal)")
    p.add_argument("--color", default="truecolor",
                   choices=["none", "256", "truecolor"],
                   help="Color mode (default: truecolor)")
    p.add_argument("--invert", action="store_true",
                   help="Invert brightness mapping")
    p.add_argument("--edge", action="store_true",
                   help="Apply Sobel edge detection")
    p.add_argument("--braille", action="store_true",
                   help="Use Braille ultra-HD dot-matrix rendering")
    p.add_argument("--output", "-o",
                   help="Save result to file (.txt, .html, or .png)")
    p.add_argument("--no-audio", action="store_true",
                   help="Disable audio playback for video files")
    return p


def _run_cli(args: argparse.Namespace) -> None:
    """Execute in non-interactive CLI mode."""
    console = Console()
    ext = os.path.splitext(args.file)[1].lower()

    if ext in VIDEO_EXTS:
        if args.output:
            console.print(
                "[bold yellow]Warning:[/] --output is not supported for "
                "video files (use it with images instead)."
            )
        player = VideoPlayer(
            width=args.width,
            charset=args.charset,
            color_mode=args.color,
            invert=args.invert,
            edge_detect=args.edge,
            braille=args.braille,
            no_audio=args.no_audio,
        )
        player.play(args.file)
        return

    if ext not in IMAGE_EXTS:
        console.print(f"[bold red]Error:[/] Unsupported file format '{ext}'")
        sys.exit(1)

    converter = AsciiConverter(
        width=args.width,
        charset=args.charset,
        color_mode=args.color,
        invert=args.invert,
        edge_detect=args.edge,
        braille=args.braille,
    )

    result = converter.convert_image(args.file)
    console.print(result.text)

    if args.output:
        _save_result(result, args.output, None, console)


# ---------------------------------------------------------------------------
# Interactive mode
# ---------------------------------------------------------------------------

def _run_interactive() -> None:
    """Launch the full interactive terminal UI."""
    console = Console()
    ui = TerminalUI(console)
    settings = dict(DEFAULT_SETTINGS)

    # Enable virtual terminal processing on Windows
    _enable_vt_processing()

    show_banner(console)

    last_result: AsciiResult | None = None

    while True:
        choice = ui.main_menu()

        if choice == "1":
            # --- Convert image ---
            path = ui.select_file(mode="image")
            if path is None:
                continue

            converter = AsciiConverter(
                width=settings["width"],
                charset=settings["charset"],
                color_mode=settings["color_mode"],
                invert=settings["invert"],
                edge_detect=settings["edge_detect"],
                braille=settings["braille"],
            )

            ui.info("Converting...")
            try:
                result = converter.convert_image(path)
            except Exception as exc:
                ui.error(f"Conversion failed: {exc}")
                continue

            last_result = result
            ui.display_result(
                result.text,
                title=f"{os.path.basename(path)}  ({result.width}×{result.height})",
            )
            ui.info(
                f"Source: {result.source_size[0]}×{result.source_size[1]}  |  "
                f"Charset: {result.charset_name}  |  Color: {result.color_mode}"
            )

            # Save dialog
            fmt, save_path = ui.save_dialog()
            if fmt and save_path:
                _save_result(result, save_path, fmt, console)

        elif choice == "2":
            # --- Play video ---
            path = ui.select_file(mode="video")
            if path is None:
                continue

            player = VideoPlayer(
                width=settings["width"],
                charset=settings["charset"],
                color_mode=settings["color_mode"],
                invert=settings["invert"],
                edge_detect=settings["edge_detect"],
                braille=settings["braille"],
            )
            player.play(path)

        elif choice == "3":
            # --- Charset preview ---
            ui.show_charset_preview()

        elif choice == "4":
            # --- Settings ---
            ui.settings_panel(settings)

        elif choice == "5":
            console.print()
            console.print("[dim]  Goodbye! ✦[/]")
            console.print()
            break


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _save_result(result: AsciiResult, path: str, fmt: str | None, console: Console) -> None:
    """Save *result* in the format implied by *fmt* or the file extension of *path*."""
    if not fmt:
        ext = os.path.splitext(path)[1].lower()
        fmt = "html" if ext == ".html" else "png" if ext == ".png" else "txt"

    if fmt == "html":
        save_as_html(result, path)
    elif fmt == "png":
        save_as_png(result, path)
    else:
        save_as_txt(result, path)
    console.print(f"  [bold bright_green]✔[/] Saved to [bold]{path}[/]")


def _enable_vt_processing() -> None:
    """Enable ANSI/VT escape sequence processing on Windows 10+."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        # STD_OUTPUT_HANDLE = -11
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        # ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.file:
        _run_cli(args)
    else:
        _run_interactive()


if __name__ == "__main__":
    main()
