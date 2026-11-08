"""Python wrappers for Hyprland system utilities."""


def __getattr__(name: str) -> str:
    # Looked up on demand: importing importlib.metadata adds ~15ms to every wrp start
    if name == "__version__":
        from importlib.metadata import version

        return version("matuwrap")
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
