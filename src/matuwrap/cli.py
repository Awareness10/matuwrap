"""CLI entry point for matuwrap."""

import importlib
import pkgutil
import sys
from types import ModuleType

# Lazy: rich and the theme load only when help or an error is printed, so
# plain-text commands like `get_colors` (run by the shell prompt) skip them
lazy from rich.markup import escape
lazy from rich.padding import Padding
lazy from rich.table import Table

from matuwrap import commands
lazy from matuwrap.core.theme import console, print_error

_HELP_FLAGS = ("-h", "--help")


def _command_names() -> list[str]:
    """Names of the modules in the commands package (without importing them)."""
    return [m.name for m in pkgutil.iter_modules(commands.__path__) if not m.name.startswith("_")]


def _import_command(name: str) -> ModuleType | None:
    """Import a command module; None if it doesn't define COMMAND."""
    module = importlib.import_module(f"matuwrap.commands.{name}")
    return module if hasattr(module, "COMMAND") else None


def _discover_commands() -> dict[str, dict]:
    """Import every command and return {name: COMMAND}. Only needed for the overview help."""
    discovered = {}
    for name in _command_names():
        module = _import_command(name)
        if module is not None:
            discovered[name] = module.COMMAND
    return discovered


def _print_rows(rows: list[tuple[str, str]]) -> None:
    """Print aligned (name, description) rows; long descriptions wrap in their column."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(no_wrap=True)
    grid.add_column()
    for row in rows:
        grid.add_row(*row)
    console.print(Padding(grid, (0, 0, 0, 2)))


def _print_options() -> None:
    console.print("\n[label]Options:[/label]")
    console.print("  [value]-h[/value], [value]--help[/value]      Show this help message")


def _print_help(cmds: dict[str, dict]) -> None:
    """Print the overview of all commands."""
    console.print("[title]matuwrap[/title] [muted]─[/muted] Styled CLI with matugen, with PyO3 (maturin) wrapping\n")
    console.print("[label]Usage:[/label]  wrp [value]<command>[/value] [muted]\\[args][/muted]\n")
    console.print("[label]Commands:[/label]")

    rows = []
    for name, meta in cmds.items():
        args = meta.get("args", "")
        arg_part = f" [muted]{escape(args)}[/muted]" if args else ""
        description = escape(meta["description"])
        if meta.get("subcommands"):
            subs = ", ".join(s[0] for s in meta["subcommands"])
            description += f"\n[muted]└ {escape(subs)}[/muted]"
        rows.append((f"[value]{name}[/value]{arg_part}", description))
    _print_rows(rows)

    _print_options()
    console.print("\nRun [value]wrp <command> --help[/value] for details on a command")


def _print_command_help(name: str, meta: dict) -> None:
    """Print help for a single command, built from its COMMAND metadata."""
    args = meta.get("args", "")
    arg_part = f" [muted]{escape(args)}[/muted]" if args else ""
    console.print(f"[title]wrp {name}[/title] [muted]─[/muted] {escape(meta['description'])}\n")
    console.print(f"[label]Usage:[/label]  wrp [value]{name}[/value]{arg_part}")

    subcommands = meta.get("subcommands") or []
    if subcommands:
        console.print("\n[label]Subcommands:[/label]")
        rows = []
        for sub, sub_args, description in subcommands:
            sub_args_part = f" [muted]{escape(sub_args)}[/muted]" if sub_args else ""
            rows.append((f"[value]{escape(sub)}[/value]{sub_args_part}", escape(description)))
        _print_rows(rows)

    _print_options()


def main(argv: list[str] | None = None) -> int:
    """Main entry point."""
    if argv is None:
        argv = sys.argv[1:]

    if not argv or argv[0] in _HELP_FLAGS:
        _print_help(_discover_commands())
        return 0

    # Import only the requested command: loading all of them (hue pulls in requests) slows every run
    name, *rest = argv
    module = _import_command(name) if name in _command_names() else None
    if module is None:
        print_error(f"Unknown command: {name}")
        console.print("Run [value]wrp --help[/value] for usage")
        return 1

    if any(arg in _HELP_FLAGS for arg in rest):
        _print_command_help(name, module.COMMAND)
        return 0

    return module.run(*rest)


if __name__ == "__main__":
    sys.exit(main())
