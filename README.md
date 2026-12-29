<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/img/logo-dark.svg">
    <img src="assets/img/logo-light.svg" alt="matuwrap" width="520">
  </picture>
</h1>

Hyprland system utilities with matugen-themed output and native Rust acceleration.

![Image 1](assets/img/wrp1.png)
![Image 2](assets/img/monitors1.png)

## Install

Requires Rust toolchain and [maturin](https://github.com/PyO3/maturin).

```bash
# Sync dependencies
uv sync

# Build and install
uv run maturin build --release
uv tool install .
```

Or straight from GitHub (still needs the Rust toolchain; uv builds the native module via maturin):

```bash
uv tool install git+https://github.com/Awareness10/matuwrap
```

For development:

```bash
# Sync dependencies
uv sync

# Build and run
uv run maturin develop --release   # Build + install to local .venv
uv run wrp monitors                # Run from .venv
```

Alternative: Makefile

| Command              | Description                             |
| -------------------- | --------------------------------------- |
| `make test`          | Run tests with verbose output           |
| `make coverage`      | Run tests + terminal coverage report    |
| `make coverage-html` | Run tests + open html-report in Browser |
| `make build`         | Release build (maturin)                 |
| `make dev`           | Dev build (maturin)                     |
| `make clean`         | Remove build artifacts                  |


## Usage

```bash
wrp
wrp -h                             # Show help
wrp <command> -h                   # Show help for one command

wrp monitors                       # Show monitor info
wrp sysinfo                        # Show system, CPU, memory and disk info
wrp sysinfo cpu                    # Same, plus live CPU usage (~200 ms slower)
wrp audio                          # Toggle HDMI/Headset
wrp audio show                     # Show current sinks
wrp sunshine                       # Show status
wrp sunshine start|stop            # Control service
wrp sunshine monitors              # List capture monitors
wrp sunshine monitor DP-1          # Set capture monitor
wrp hue                            # Same as wrp hue list
wrp hue <on/off> <id>              # Turn on light <id>
wrp hue color <id> "<HEX>"         # Set color "<HEX>" for light <id>
wrp hue brightness <id> <percent>  # Set brightness <percent> for light <id>
wrp hue theme <id>                 # Set color to THEME_PRIMARY for light <id>
wrp get_colors                     # Get primary color from theme
wrp get_colors ps1                 # Get PS1 prompt precomputed with style
wrp get_colors --json              # Full palette as JSON (swatches in a terminal, plain when piped)
wrp hue gui                        # Open graphical user interface
wrp install bash                   # Install bash PS1 + fastfetch integration
```

## Shell integration

`wrp install bash` writes `~/.config/matuwrap/scripts/matuwrap` and sources it
from `~/.bashrc`. It colors the PS1 (git + venv aware) and fastfetch with the
current palette, and runs `ff` (fastfetch, if installed) on shell startup.

Logos are optional; set them in `~/.bashrc` **before** the `source` line:

```bash
export MW_FF_LOGO=~/.config/fastfetch/logos/my-logo.txt   # text logo
export MW_FF_IMAGE=~/Pictures/my-logo.png                 # image logo
export MW_FF_IMAGE_WIDTH=30 MW_FF_IMAGE_HEIGHT=20         # image size in cells (default 30x20)
source ~/.config/matuwrap/scripts/matuwrap
```

```bash
ff              # run with the saved mode (default: text)
ff text|image   # run once in that mode
ff-toggle       # switch the saved mode between text and image
```

- **Text mode** shows `MW_FF_LOGO`, or fastfetch's built-in Arch logo if it isn't set or doesn't exist.
- **Image mode** shows `MW_FF_IMAGE` with the kitty graphics protocol (`--logo-type kitty-direct`). It works in kitty, ghostty and WezTerm, but not over SSH. kitty and ghostty only render PNG this way. Anywhere else, or without `MW_FF_IMAGE`, it falls back to text mode.
- A leading `~/` is expanded even if the value is quoted.
- The saved mode lives in `${XDG_STATE_HOME:-~/.local/state}/matuwrap/ff-logo`.

## Performance

Native Rust module (`wrp_native`) provides significant speedups:

| Operation | Before | After | Speedup |
|-----------|--------|-------|---------|
| Matugen colors (cached) | 345ms | 0.02ms | ~15,000x |
| Hyprland IPC | 2.1ms | 0.05ms | ~40x |

- **Color caching**: Matugen results cached to `~/.cache/matuwrap/colors.json`, keyed on the wallpaper symlink's resolved target and its mtime; matugen runs with `--dry-run`, so it never re-applies your templates or wallpaper
- **Hyprland IPC**: Direct Unix socket communication instead of spawning `hyprctl`

## Adding Commands

Create a file in `src/matuwrap/commands/`:

```python
# src/matuwrap/commands/mycommand.py
"""Short description."""

COMMAND = {
    "description": "What this command does",
    "args": "<arg>",       # optional
    "subcommands": [       # optional
        ("sub", "<arg>", "Subcommand description"),
    ],
}

def run(*args: str) -> int:
    if args and args[0] == "sub":
        return do_sub(args[1])
    return do_default()
```

Auto-discovered. Available immediately as `wrp mycommand`.

## Theme Helpers

Import from `matuwrap.core.theme`:

| Function | Purpose |
|----------|---------|
| `print_header(text)` | Section headers |
| `print_kv(label, value)` | Key-value pairs |
| `print_success/error/warning/info(text)` | Status messages |
| `fmt(value, unit="")` | Type-aware formatting |
| `create_table(*columns)` | Styled tables |
| `console` | Rich console instance |

## Architecture

```
src/matuwrap/
├── assets/
│   └── img/
├── commands/
│   ├── __init__.py
│   ├── .env
│   ├── audio.py
│   ├── get_colors.py
│   ├── hue.py
│   ├── install.py
│   ├── monitors.py
│   ├── sunshine.py
│   └── sysinfo.py
├── core/
│   ├── __init__.py
│   ├── colors.py
│   ├── hyprland.py
│   ├── notify.py
│   ├── systemd.py
│   └── theme.py
├── gui/
│   ├── __init__.py
│   └── hue_gui.py
├── cli.py
├── __init__.py
├── py.typed
├── wrp_native.cpython-314-x86_64-linux-gnu.so (*)
└── wrp_native.pyi

rust/
├── src
│   └── lib.rs
├── Cargo.lock
└── Cargo.toml 
```
(\*) *generated file*