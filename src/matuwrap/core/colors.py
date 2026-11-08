"""Dynamic color generation using matugen with native caching."""

from dataclasses import dataclass
from pathlib import Path

from matuwrap.wrp_native import get_cached_colors

WALLPAPER_PATH = Path.home() / ".current.wall"


@dataclass
class Colors:
    """Material You color scheme from matugen."""

    primary: str
    on_primary: str
    primary_container: str
    on_primary_container: str
    secondary: str
    on_secondary: str
    secondary_container: str
    tertiary: str
    error: str
    surface: str
    on_surface: str
    surface_container: str
    outline: str
    outline_variant: str

    @classmethod
    def default(cls) -> "Colors":
        """Fallback colors when matugen unavailable."""
        return cls(
            primary="#7aa2f7",
            on_primary="#1a1b26",
            primary_container="#3d59a1",
            on_primary_container="#c0caf5",
            secondary="#9ece6a",
            on_secondary="#1a1b26",
            secondary_container="#414868",
            tertiary="#bb9af7",
            error="#f7768e",
            surface="#1a1b26",
            on_surface="#c0caf5",
            surface_container="#24283b",
            outline="#565f89",
            outline_variant="#414868",
        )

    @classmethod
    def from_dict(cls, c: dict) -> "Colors":
        """Create Colors from a dict, using defaults for missing keys."""
        defaults = cls.default()
        return cls(
            primary=c.get("primary", defaults.primary),
            on_primary=c.get("on_primary", defaults.on_primary),
            primary_container=c.get("primary_container", defaults.primary_container),
            on_primary_container=c.get("on_primary_container", defaults.on_primary_container),
            secondary=c.get("secondary", defaults.secondary),
            on_secondary=c.get("on_secondary", defaults.on_secondary),
            secondary_container=c.get("secondary_container", defaults.secondary_container),
            tertiary=c.get("tertiary", defaults.tertiary),
            error=c.get("error", defaults.error),
            surface=c.get("surface", defaults.surface),
            on_surface=c.get("on_surface", defaults.on_surface),
            surface_container=c.get("surface_container", defaults.surface_container),
            outline=c.get("outline", defaults.outline),
            outline_variant=c.get("outline_variant", defaults.outline_variant),
        )


def get_colors(wallpaper: Path | None = None) -> Colors:
    """Get color scheme from wallpaper using matugen.

    Uses the native module's cache (keyed by wallpaper target + mtime).
    Falls back to default colors if there is no wallpaper or matugen fails.
    """
    path = wallpaper or WALLPAPER_PATH

    if not path.exists():
        return Colors.default()

    colors = get_cached_colors(str(path.resolve()))
    if colors is None:
        return Colors.default()
    return Colors.from_dict(colors)
