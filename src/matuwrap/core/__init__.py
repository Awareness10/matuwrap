"""Core utilities and shared components."""

# Lazy so that importing e.g. matuwrap.core.colors doesn't load rich via theme
lazy from matuwrap.core.theme import console, THEME
lazy from matuwrap.core.notify import notify

__all__ = ["console", "THEME", "notify"]
