"""
Animated startup banner for ASCII Art Converter.

Uses Rich for gradient coloring and a smooth reveal animation.
"""

import time

from rich.console import Console
from rich.text import Text
from rich.panel import Panel
from rich.align import Align

# Block-letter ASCII banner (hand-crafted for consistent width)
LOGO = r"""
   ██████╗ ███████╗ ██████╗██╗██╗      █████╗ ██████╗ ████████╗
  ██╔══██╗██╔════╝██╔════╝██║██║     ██╔══██╗██╔══██╗╚══██╔══╝
  ███████║███████╗██║     ██║██║     ███████║██████╔╝   ██║   
  ██╔══██║╚════██║██║     ██║██║     ██╔══██║██╔══██╗   ██║   
  ██║  ██║███████║╚██████╗██║██║     ██║  ██║██║  ██║   ██║   
  ╚═╝  ╚═╝╚══════╝ ╚═════╝╚═╝╚═╝     ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝"""

SUBTITLE = "Terminal Image & Video → ASCII Converter"
VERSION = "v1.0.0"

# Gradient color stops (hue walk: magenta → cyan → green → gold)
GRADIENT_COLORS = [
    (199, 125, 255),  # lavender
    (150, 100, 255),  # purple
    (100, 140, 255),  # blue
    (80,  200, 255),  # cyan
    (100, 255, 218),  # mint
    (180, 255, 150),  # lime
    (255, 220, 100),  # gold
]


def _lerp_color(c1: tuple, c2: tuple, t: float) -> tuple:
    """Linearly interpolate between two RGB colors."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _gradient_color(fraction: float) -> tuple:
    """Pick an RGB color along the multi-stop gradient."""
    n = len(GRADIENT_COLORS) - 1
    idx = fraction * n
    lo = int(idx)
    hi = min(lo + 1, n)
    t = idx - lo
    return _lerp_color(GRADIENT_COLORS[lo], GRADIENT_COLORS[hi], t)


def _colorize_logo(logo: str) -> Text:
    """Apply a vertical gradient to each row of the logo."""
    lines = logo.strip("\n").splitlines()
    text = Text()
    for i, line in enumerate(lines):
        frac = i / max(len(lines) - 1, 1)
        r, g, b = _gradient_color(frac)
        text.append(line, style=f"bold rgb({r},{g},{b})")
        text.append("\n")
    return text


def show_banner(console: Console | None = None, animate: bool = True) -> None:
    """Render the startup banner with an optional reveal animation.

    Parameters
    ----------
    console : rich.console.Console, optional
        Console instance to print to (creates one if omitted).
    animate : bool
        When *True*, lines are revealed one-by-one with a short delay.
    """
    if console is None:
        console = Console()

    lines = LOGO.strip("\n").splitlines()

    if animate:
        console.print()
        for i, line in enumerate(lines):
            frac = i / max(len(lines) - 1, 1)
            r, g, b = _gradient_color(frac)
            styled = Text(line, style=f"bold rgb({r},{g},{b})")
            console.print(Align.center(styled))
            time.sleep(0.06)
        time.sleep(0.15)
    else:
        colored_logo = _colorize_logo(LOGO)
        console.print(Align.center(colored_logo))

    # Subtitle & version
    sub = Text()
    sub.append(f"  ✦ {SUBTITLE} ✦  ", style="bold bright_white")
    console.print(Align.center(sub))

    ver = Text()
    ver.append(f"  {VERSION}  ", style="dim italic")
    console.print(Align.center(ver))
    console.print()
