"""Tests for matuwrap.commands.sysinfo module."""

import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from matuwrap.commands import sysinfo
from matuwrap.core.theme import console

_ANSI = re.compile(r"\x1b\[[0-9;]*m")

MEMINFO = """\
MemTotal:       16000000 kB
MemFree:         2000000 kB
MemAvailable:    6000000 kB
SwapTotal:       4000000 kB
SwapFree:        3000000 kB
"""

def _write(tmp: str, name: str, text: str) -> Path:
    path = Path(tmp) / name
    path.write_text(text)
    return path


class TestSwap(unittest.TestCase):
    """swap() reads /proc/meminfo, since the native module only reports RAM."""

    def test_swap_from_proc_meminfo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write(tmp, "meminfo", MEMINFO)
            with mock.patch.object(sysinfo, "MEMINFO_PATH", path):
                self.assertEqual(sysinfo.swap(), (4000000 * 1024, 1000000 * 1024))


class TestFormatting(unittest.TestCase):
    def test_uptime(self):
        self.assertEqual(sysinfo.format_uptime(59), "0m")
        self.assertEqual(sysinfo.format_uptime(3 * 3600 + 5 * 60), "3h 5m")
        self.assertEqual(sysinfo.format_uptime(2 * 86400 + 3600), "2d 1h 0m")

    def test_bytes(self):
        self.assertEqual(sysinfo.format_bytes(512 * 1024**2), (0.5, "GiB"))
        self.assertEqual(sysinfo.format_bytes(16 * 1024**3), (16.0, "GiB"))
        self.assertEqual(sysinfo.format_bytes(2 * 1024**4), (2.0, "TiB"))

    def test_bar_clamps_percent(self):
        for percent in (-5, 0, 42, 100, 150):
            plain = _ANSI.sub("", console.render_str(sysinfo.usage_bar(percent)).plain)
            self.assertEqual(plain.count("━"), sysinfo.BAR_WIDTH)


class TestRun(unittest.TestCase):
    """run() prints every section and exits 0; live CPU usage is opt-in."""

    def _run(self, *args: str, version: str | None = "0.57.1") -> tuple[int, str, mock.Mock]:
        with mock.patch.object(sysinfo, "cpu_usage", return_value=33.3) as cpu, \
                mock.patch.object(sysinfo, "_hyprland_version", return_value=version), \
                console.capture() as cap:
            code = sysinfo.run(*args)
        return code, _ANSI.sub("", cap.get()), cpu

    def test_run_prints_sections(self):
        code, out, _ = self._run()
        self.assertEqual(code, 0)
        for section in ("System", "CPU", "Memory", "Disk", "Load"):
            self.assertIn(section, out)
        self.assertIn("Hyprland", out)
        self.assertIn("0.57.1", out)

    def test_default_skips_cpu_sample(self):
        """The CPU sample waits 200 ms, so the default run doesn't take it."""
        code, out, cpu = self._run()
        self.assertEqual(code, 0)
        cpu.assert_not_called()
        self.assertNotIn("33.3%", out)

    def test_cpu_subcommand_samples_usage(self):
        code, out, cpu = self._run("cpu")
        self.assertEqual(code, 0)
        cpu.assert_called_once_with()
        self.assertIn("33.3%", out)
        self.assertIn("Memory", out)

    def test_unknown_subcommand_fails(self):
        code, out, _ = self._run("nope")
        self.assertEqual(code, 1)
        self.assertIn("nope", out)

    def test_run_without_hyprland(self):
        code, out, _ = self._run(version=None)
        self.assertEqual(code, 0)
        self.assertNotIn("Hyprland", out)

if __name__ == "__main__":
    unittest.main()
