"""
ANSI color engine for terminal output.

Supports three color modes:
  - "none"       : no color (plain text)
  - "256"        : ANSI 256-color palette
  - "truecolor"  : 24-bit true-color (modern terminals)
"""

from functools import lru_cache

# Reset all styling
RESET = "\033[0m"


# ---------------------------------------------------------------------------
# True-color (24-bit) helpers
# ---------------------------------------------------------------------------

def truecolor_fg(r: int, g: int, b: int) -> str:
    """Return an escape sequence that sets the foreground to an RGB color."""
    return f"\033[38;2;{r};{g};{b}m"


def truecolor_bg(r: int, g: int, b: int) -> str:
    """Return an escape sequence that sets the background to an RGB color."""
    return f"\033[48;2;{r};{g};{b}m"


# ---------------------------------------------------------------------------
# ANSI 256-color helpers
# ---------------------------------------------------------------------------

@lru_cache(maxsize=4096)
def rgb_to_ansi256(r: int, g: int, b: int) -> int:
    """Map an RGB triplet to the nearest ANSI-256 color index.

    Uses the 6×6×6 color cube (indices 16–231) for chromatic colors
    and the 24-step grayscale ramp (indices 232–255) for near-gray values.
    """
    # Check if the color is near-gray
    if r == g == b:
        if r < 8:
            return 16
        if r > 248:
            return 231
        return round((r - 8) / 247 * 24) + 232

    # Map into the 6×6×6 cube
    ri = round(r / 255 * 5)
    gi = round(g / 255 * 5)
    bi = round(b / 255 * 5)
    return 16 + 36 * ri + 6 * gi + bi


def ansi256_fg(r: int, g: int, b: int) -> str:
    """Return a 256-color foreground escape sequence for the given RGB."""
    return f"\033[38;5;{rgb_to_ansi256(r, g, b)}m"


def ansi256_bg(r: int, g: int, b: int) -> str:
    """Return a 256-color background escape sequence for the given RGB."""
    return f"\033[48;5;{rgb_to_ansi256(r, g, b)}m"


# ---------------------------------------------------------------------------
# Unified interface
# ---------------------------------------------------------------------------

def fg(r: int, g: int, b: int, mode: str = "truecolor") -> str:
    """Return a foreground color escape sequence using the given mode.

    *mode* must be ``"truecolor"``, ``"256"``, or ``"none"``.
    """
    if mode == "truecolor":
        return truecolor_fg(r, g, b)
    if mode == "256":
        return ansi256_fg(r, g, b)
    return ""


def bg(r: int, g: int, b: int, mode: str = "truecolor") -> str:
    """Return a background color escape sequence using the given mode."""
    if mode == "truecolor":
        return truecolor_bg(r, g, b)
    if mode == "256":
        return ansi256_bg(r, g, b)
    return ""


def colorize(text: str, r: int, g: int, b: int, mode: str = "truecolor",
             bg_r: int | None = None, bg_g: int | None = None,
             bg_b: int | None = None) -> str:
    """Wrap *text* with foreground (and optionally background) color codes."""
    if mode == "none":
        return text
    prefix = fg(r, g, b, mode)
    if bg_r is not None and bg_g is not None and bg_b is not None:
        prefix += bg(bg_r, bg_g, bg_b, mode)
    return f"{prefix}{text}{RESET}"
