<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/img/logo-dark.svg">
    <img src="assets/img/logo-light.svg" alt="matuwrap" width="520">
  </picture>
</h1>

<p align="center">Hyprland tools for the terminal, in the colors of your wallpaper.</p>

![wrp monitors with three different wallpapers](assets/img/palettes.webp)

The colors come from [matugen](https://github.com/InioX/matugen), or from
[Aw-Shell](https://github.com/Awareness10/Aw-Shell) if you use it. Change the wallpaper and the next
command follows. The slow parts are written in Rust, so most commands finish in about 30 ms.

## Install

```bash
uv tool install git+https://github.com/Awareness10/matuwrap
```

This builds the Rust module, so you need [uv](https://docs.astral.sh/uv/) and a
[Rust toolchain](https://rustup.rs). It runs on Python 3.15, which uv downloads if it is missing.

| For | You need |
|---|---|
| Colors | matugen, and your wallpaper (or a link to it) at `~/.current.wall` |
| `wrp monitors` | Hyprland |
| `wrp audio` | PipeWire with `wpctl` |
| `wrp sunshine` | Sunshine as a systemd user service |
| `wrp hue` | A Philips Hue bridge |

Without a wallpaper or matugen, the colors are Tokyo Night.

## Commands

<img src="assets/img/sysinfo.webp" alt="wrp sysinfo cpu" width="520">

| Command | What it does |
|---|---|
| `wrp monitors` | Monitors with resolution, position, scale and workspace |
| `wrp sysinfo` | System, CPU, memory and disks. Add `cpu` for live usage, which takes 200 ms more |
| `wrp audio` | Switches the sound between HDMI and headset. `show` lists the outputs |
| `wrp sunshine` | Status of Sunshine. Also `start`, `stop`, `restart` and `logs` |
| `wrp sunshine monitor DP-1` | Chooses the monitor to stream. `monitors` lists them |
| `wrp get_colors` | The main color. `--json` gives the full palette |
| `wrp hue` | Philips Hue lights, see below |
| `wrp install bash` | Prompt and fastfetch in the same colors, see below |

`wrp` lists every command, and `wrp <command> -h` explains one.

`wrp audio` finds the two outputs by name. The names are at the top of `_toggle` in
[`audio.py`](src/matuwrap/commands/audio.py), and set for my hardware.

### Philips Hue

Set `HUE_BRIDGE_IP` and `HUE_USERNAME` in your environment first.

```bash
wrp hue                      # list the lights
wrp hue on 1                 # or off
wrp hue brightness 1 200     # 0 to 254
wrp hue color 1 "#ff8800"
wrp hue temp 1 300           # 153 to 500
wrp hue theme 1              # the main color of your wallpaper
wrp hue gui                  # a window with all lights
```

## Shell integration

```bash
wrp install bash
```

This writes `~/.config/matuwrap/scripts/matuwrap` and sources it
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

## Speed

Measured on a Ryzen 7 7700X, median of repeated runs:

| | Without matuwrap's Rust module | With it |
|---|---|---|
| Palette of the wallpaper | 246 ms (`matugen`) | 0.01 ms (cached) |
| Ask Hyprland for the monitors | 2.4 ms (`hyprctl`) | 0.04 ms (socket) |

- The palette is cached until the wallpaper changes. matugen runs with `--dry-run`, so it never
  applies your templates again.
- Heavy Python modules load only when a command needs them. `wrp get_colors`, which the prompt runs,
  takes 16 ms in total.

## Development

```bash
git clone https://github.com/Awareness10/matuwrap && cd matuwrap
uv sync
make dev                     # build the Rust module into .venv
uv run --no-sync wrp monitors
make test
```

`make coverage` prints a coverage report, and `make build` installs your copy as `wrp`.

### Add a command

Put a file in `src/matuwrap/commands/`. It works right away as `wrp mycommand`, with `--help`
made from `COMMAND`.

```python
# src/matuwrap/commands/mycommand.py
from matuwrap.core.theme import print_success

COMMAND = {
    "description": "What this command does",
    "subcommands": [                      # optional
        ("sub", "<arg>", "What sub does"),
    ],
}

def run(*args: str) -> int:
    print_success("It works")
    return 0
```

### Theme helpers

Import from `matuwrap.core.theme`:

| Function | Purpose |
|----------|---------|
| `print_header(text)` | Section headers |
| `print_kv(label, value)` | Key-value pairs |
| `print_success/error/warning/info(text)` | Status messages |
| `fmt(value, unit="")` | Type-aware formatting |
| `create_table(*columns)` | Styled tables |
| `console` | Rich console instance |
