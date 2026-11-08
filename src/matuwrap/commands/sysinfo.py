"""Show system information: host, CPU, memory and disk usage."""

import os
import platform
import shutil
import socket
import time
from pathlib import Path

from matuwrap.core import hyprland
from matuwrap.core.theme import fmt, print_error, print_header, print_kv
from matuwrap.wrp_native import cpu_usage, memory_info

COMMAND = {
    "description": "Show system, CPU, memory and disk info",
    "subcommands": [
        ("cpu", "", "Also sample live CPU usage (adds ~200 ms)"),
    ],
}

MEMINFO_PATH = Path("/proc/meminfo")
CPUINFO_PATH = Path("/proc/cpuinfo")
BAR_WIDTH = 20


# ============================================================================
# Data
# ============================================================================


def _read_meminfo() -> dict[str, int]:
    """Parse /proc/meminfo into {field: bytes} (used for swap, which the native module doesn't report)."""
    values = {}
    for line in MEMINFO_PATH.read_text().splitlines():
        key, _, rest = line.partition(":")
        parts = rest.split()
        if parts and parts[0].isdigit():
            values[key] = int(parts[0]) * 1024  # values are in kB
    return values


def swap() -> tuple[int, int]:
    """Return (total, used) swap in bytes."""
    info = _read_meminfo()
    total = info.get("SwapTotal", 0)
    return total, total - info.get("SwapFree", 0)


def _cpu_model() -> str:
    try:
        for line in CPUINFO_PATH.read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def _os_name() -> str:
    try:
        return platform.freedesktop_os_release().get("PRETTY_NAME", platform.system())
    except OSError:
        return platform.system()


def _hyprland_version() -> str | None:
    """Return the running Hyprland version, or None outside Hyprland."""
    try:
        return hyprland.get_version().get("version")
    except hyprland.HyprlandError:  # not running under Hyprland
        return None


def _mounts() -> list[str]:
    """Root, plus home when it lives on a separate disk.

    Btrfs subvolumes get their own st_dev but share space with root, so also
    require the usage numbers to differ.
    """
    mounts = ["/"]
    home = Path.home()
    try:
        if home.stat().st_dev != Path("/").stat().st_dev and shutil.disk_usage(home) != shutil.disk_usage("/"):
            mounts.append(str(home))
    except OSError:
        pass
    return mounts


# ============================================================================
# Formatting
# ============================================================================


def format_uptime(seconds: float) -> str:
    """Format seconds as e.g. '2d 1h 0m'."""
    minutes = int(seconds) // 60
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if days or hours:
        parts.append(f"{hours}h")
    parts.append(f"{minutes}m")
    return " ".join(parts)


def format_bytes(n: int) -> tuple[float, str]:
    """Return (value, unit) in GiB, or TiB for very large values."""
    if n >= 1024**4:
        return round(n / 1024**4, 1), "TiB"
    return round(n / 1024**3, 1), "GiB"


def _size(n: int) -> str:
    value, unit = format_bytes(n)
    return fmt(value, f" {unit}")


def usage_bar(percent: float) -> str:
    """Return a colored bar (markup) for a 0-100 percentage."""
    percent = max(0.0, min(100.0, percent))
    filled = round(percent / 100 * BAR_WIDTH)
    style = "success" if percent < 60 else "warning" if percent < 85 else "error"
    return f"[{style}]{'━' * filled}[/{style}][muted]{'━' * (BAR_WIDTH - filled)}[/muted]"


def _usage_line(percent: float, used: int | None = None, total: int | None = None) -> str:
    line = f"{usage_bar(percent)} {fmt(round(percent, 1), '%')}"
    if used is not None and total is not None:
        line += f"  {_size(used)} [muted]/[/muted] {_size(total)}"
    return line


# ============================================================================
# Command
# ============================================================================


def run(*args: str) -> int:
    """Print system information; `cpu` adds a live CPU usage sample."""
    if args and args[0] != "cpu":
        print_error(f"Unknown subcommand: {fmt(args[0])}")
        return 1
    # Sampling CPU usage means waiting 200 ms between two snapshots, so it's opt-in
    sample_cpu = bool(args)

    print_header("System")
    print_kv("Host", fmt(socket.gethostname()))
    print_kv("OS", fmt(_os_name()))
    print_kv("Kernel", fmt(platform.release()))
    print_kv("Uptime", fmt(format_uptime(time.clock_gettime(time.CLOCK_BOOTTIME))))
    version = _hyprland_version()
    if version:
        print_kv("Hyprland", fmt(version))

    print_header("CPU")
    print_kv("Model", fmt(_cpu_model()))
    print_kv("Cores", fmt(os.cpu_count() or 0))
    if sample_cpu:
        print_kv("Usage", _usage_line(cpu_usage()))
    load = " ".join(fmt(round(v, 2)) for v in os.getloadavg())
    print_kv("Load", f"{load} [muted](1, 5, 15 min)[/muted]")

    print_header("Memory")
    total, used, _available = memory_info()
    print_kv("RAM", _usage_line(used / total * 100 if total else 0, used, total))
    swap_total, swap_used = swap()
    if swap_total:
        print_kv("Swap", _usage_line(swap_used / swap_total * 100, swap_used, swap_total))

    print_header("Disk")
    for mount in _mounts():
        disk = shutil.disk_usage(mount)
        print_kv(mount, _usage_line(disk.used / disk.total * 100 if disk.total else 0, disk.used, disk.total))

    return 0
