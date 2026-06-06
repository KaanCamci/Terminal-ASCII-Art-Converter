"""
Character set definitions for ASCII art conversion.

Each charset is a string of characters ordered by optical density
(lightest to darkest). The converter maps pixel brightness to the
appropriate character based on its position in the string.
"""


# ---------------------------------------------------------------------------
# Charset registry
# ---------------------------------------------------------------------------

CHARSETS: dict[str, dict] = {
    "universal": {
        "name": "Universal Mix",
        "chars": " ¸`·∙.-'┄:╌◦─_,›┉~^\"▸;┅¡!><╍»+cr/ı\\━?z*•vL░i|)J(x✶t□nu}l{Co1Y[I]fjZawŋł►£khÞqp₹€mUbGd∑œ¢∂¥XO₽∆#þ◈◉∇◆∋∐▹☆▶∅∘✻✺▻✦✧◎◇➡∴★△✸➜⬤▽✹∈✷➤∵8ð╪0MBW$●Œ%Q▲▼▒₫&∏Ŋ₿₪₩@╬╋■▓█",
        "description": "145-level mega gradient spanning safe ASCII and Unicode elements",
    },
    "classic": {
        "name": "Classic ASCII",
        "chars": " .,:;i1tfLCG08@",
        "description": "Traditional 15-level ASCII grayscale ramp",
    },
    "minimal": {
        "name": "Minimal",
        "chars": " .:░▒▓█",
        "description": "Clean 7-level mix of ASCII and block shading",
    },
    "dot_density": {
        "name": "Dot Density",
        "chars": " ·∘∙•◦●◉◎⬤",
        "description": "Circle-based density gradient",
    },
    "blocks": {
        "name": "Block Elements",
        "chars": " ░▒▓█",
        "description": "Unicode block shade elements (5 levels)",
    },
    "braille_simple": {
        "name": "Braille Gradient",
        "chars": " ⠁⠃⠇⡇⣇⣧⣷⣿",
        "description": "Braille dots as a simple density gradient",
    },
    "geometric": {
        "name": "Geometric",
        "chars": " ·◇◆◈□■△▲▽▼●",
        "description": "Geometric shapes ordered by visual weight",
    },
    "latin_extended": {
        "name": "Latin Extended",
        "chars": " ·¸¡ıłŋœðþÞŒŊ",
        "description": "Extended Latin alphabet symbols by density",
    },
    "cyrillic": {
        "name": "Cyrillic Mix",
        "chars": " ·гтпбвдкзжфщш",
        "description": "Cyrillic characters ordered by stroke weight",
    },
    "greek": {
        "name": "Greek Mix",
        "chars": " ·ιτεοαηθφψωΩ",
        "description": "Greek letters ordered by visual weight",
    },
    "katakana": {
        "name": "Japanese Vibes",
        "chars": " ｡ｺﾉﾅﾒﾈﾑﾐﾎﾞ",
        "description": "Half-width Katakana for a cyberpunk aesthetic",
    },
    "math_symbols": {
        "name": "Math Symbols",
        "chars": " ∅∴∵∂∆∇∈∋∑∏∐",
        "description": "Mathematical operators and symbols",
    },
    "stars": {
        "name": "Stars & Sparks",
        "chars": " ∙✧✦☆★✶✷✸✹✺✻",
        "description": "Stellar theme — twinkles to supernovae",
    },
    "arrows": {
        "name": "Arrows & Pointers",
        "chars": " ·›»▸▹►▻▶➤➜➡",
        "description": "Arrow characters by visual weight",
    },
    "currency": {
        "name": "Currency",
        "chars": " ·¢€£¥₹₽₿₩₪₫",
        "description": "World currency symbols as a density ramp",
    },
    "box_drawing": {
        "name": "Box Drawing",
        "chars": " ·╌─┄╍━┅┉╋╬╪",
        "description": "Box-drawing characters by stroke density",
    },
    "dense": {
        "name": "Dense Extended",
        "chars": " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
        "description": "70-level ultra-detailed ASCII ramp for maximum tonal range",
    },
}


# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------

def get_charset(name: str) -> str:
    """Return the character string for the given charset name.

    Falls back to 'classic' if *name* is not found.
    """
    entry = CHARSETS.get(name)
    if entry is None:
        entry = CHARSETS["classic"]
    return entry["chars"]


def get_charset_info(name: str) -> dict | None:
    """Return the full metadata dict for a charset, or *None*."""
    return CHARSETS.get(name)


def list_charsets() -> list[str]:
    """Return all registered charset keys in insertion order."""
    return list(CHARSETS.keys())


def get_all_charsets_info() -> list[dict]:
    """Return a list of dicts with key, name, description, and preview."""
    result = []
    for key, data in CHARSETS.items():
        result.append({
            "key": key,
            "name": data["name"],
            "description": data["description"],
            "preview": data["chars"],
            "levels": len(data["chars"]),
        })
    return result
