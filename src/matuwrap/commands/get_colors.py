"""Matugen cached colors json command."""
import json
import re
import sys
from pathlib import Path

from matuwrap.wrp_native import get_cached_colors

# Only for --json in a terminal: scripts and the shell prompt never load rich
lazy from rich.json import JSON
lazy from matuwrap.core.theme import console

COMMAND = {
    "description": "Get cached wallpaper color",
    "subcommands": [
        ("ps1", "", "Output bash PS1 fragment with matugen colors"),
        ("--json", "", "Output the full palette as JSON (highlighted in a terminal)"),
    ],
}

WALLPAPER_PATH = Path.home() / ".current.wall"

def primary():
    colors = get_cached_colors(str(WALLPAPER_PATH))
    if not colors:
        return None

    hex_color = colors.get("primary")
    if not hex_color:
        return None

    return hex_color

def hex_to_ansi(hex_color: str) -> str:
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return f"\033[38;2;{r};{g};{b}m"

def _hex_to_ps1(hex_color: str) -> str:
    """Convert hex color to bash PS1 color escape (literal, for bash to interpret)."""
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return f"\\[\\033[38;2;{r};{g};{b}m\\]"

def ps1() -> str:
    """Output bash PS1 fragment: colored user@host:workdir."""
    colors = get_cached_colors(str(WALLPAPER_PATH))
    reset = "\\[\\033[0m\\]"

    if not colors:
        return "\\u@\\h:\\w"

    parts = []
    primary = colors.get("primary")
    if primary:
        parts.append(f"{_hex_to_ps1(primary)}\\u{reset}@{_hex_to_ps1(primary)}\\h{reset}")
    else:
        parts.append("\\u@\\h")

    parts.append(":")

    tertiary = colors.get("tertiary")
    if tertiary:
        parts.append(f"{_hex_to_ps1(tertiary)}\\w{reset}")
    else:
        parts.append("\\w")

    return "".join(parts)

_HEX_STRING = re.compile(r'"(#[0-9a-fA-F]{6})"')


def _readable_on(hex_color: str) -> str:
    """Black or white, whichever reads better on hex_color (WCAG relative luminance)."""
    def channel(c: int) -> float:
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    luminance = 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    return "#000000" if luminance > 0.179 else "#ffffff"


def print_json(colors: dict) -> None:
    """Plain JSON for scripts; in a terminal, rich highlighting with each color as its own swatch.

    The terminal output is still valid JSON text (only ANSI styling is added), so it can be copied.
    """
    text = json.dumps(colors, indent=2, sort_keys=True)
    if not sys.stdout.isatty():
        print(text)
        return
    rendered = JSON(text).text
    for match in _HEX_STRING.finditer(rendered.plain):
        hex_color = match.group(1)
        rendered.stylize(f"{_readable_on(hex_color)} on {hex_color}", match.start(1), match.end(1))
    console.print(rendered, soft_wrap=True)


def run(*args: str) -> int:
    if args and args[0] in ("--json", "json"):
        colors = get_cached_colors(str(WALLPAPER_PATH))
        if not colors:
            return 1
        print_json(dict(colors))
        return 0
    if args and args[0] == "ps1":
        print(ps1())
        return 0
    color = primary()
    if color:
        print(color)
        return 0
    return 1