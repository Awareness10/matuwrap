"""Tests for matuwrap.cli argument dispatch and help output."""

import re
import subprocess
import sys
import unittest
from unittest import mock

from matuwrap import cli
from matuwrap.core.theme import console

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _run(*argv: str) -> tuple[int, str]:
    """Run the CLI with argv and return (exit code, plain-text output)."""
    with console.capture() as cap:
        try:
            code = cli.main(list(argv))
        except SystemExit as e:  # pragma: no cover - main should return, not exit
            code = e.code
    return code, _ANSI.sub("", cap.get())


class TestMainHelp(unittest.TestCase):
    """`wrp`, `wrp -h` and `wrp --help` show the overview of all commands."""

    def test_no_args_shows_main_help(self):
        code, out = _run()
        self.assertEqual(code, 0)
        self.assertIn("Commands:", out)
        self.assertIn("sunshine", out)
        self.assertIn("hue", out)

    def test_short_and_long_flag_show_main_help(self):
        _, no_args = _run()
        for flag in ("-h", "--help"):
            code, out = _run(flag)
            self.assertEqual(code, 0)
            self.assertEqual(out, no_args)

    def test_main_help_points_to_command_help(self):
        _, out = _run("-h")
        self.assertIn("wrp <command> --help", out)


class TestCommandHelp(unittest.TestCase):
    """`wrp <command> -h` shows help for that command only, without running it."""

    def test_hue_help_lists_its_subcommands(self):
        with mock.patch("matuwrap.commands.hue.run") as run:
            code, out = _run("hue", "-h")
        run.assert_not_called()
        self.assertEqual(code, 0)
        self.assertIn("wrp hue <subcommand> [args]", out)
        self.assertIn("Control Philips Hue lights", out)
        self.assertIn("brightness <id> <0-254>", out)
        self.assertIn("Set brightness level", out)
        self.assertNotIn("Commands:", out)
        self.assertNotIn("Sunshine", out)

    def test_sunshine_help_lists_its_subcommands(self):
        with mock.patch("matuwrap.commands.sunshine.run") as run:
            code, out = _run("sunshine", "--help")
        run.assert_not_called()
        self.assertEqual(code, 0)
        self.assertIn("wrp sunshine <action>", out)
        self.assertIn("logs <n>", out)
        self.assertIn("Show last n log lines", out)
        self.assertNotIn("Philips Hue", out)

    def test_command_help_differs_from_main_help(self):
        _, main_help = _run("-h")
        _, hue_help = _run("hue", "-h")
        self.assertNotEqual(main_help, hue_help)

    def test_help_after_subcommand(self):
        with mock.patch("matuwrap.commands.sunshine.run") as run:
            code, out = _run("sunshine", "logs", "-h")
        run.assert_not_called()
        self.assertEqual(code, 0)
        self.assertIn("wrp sunshine", out)

    def test_every_command_has_help(self):
        for name, meta in cli._discover_commands().items():
            with self.subTest(command=name):
                with mock.patch(f"matuwrap.commands.{name}.run") as run:
                    code, out = _run(name, "--help")
                run.assert_not_called()
                self.assertEqual(code, 0)
                self.assertIn(f"wrp {name}", out)
                self.assertIn(meta["description"], out)

    def test_command_without_subcommands(self):
        code, out = _run("monitors", "-h")
        self.assertEqual(code, 0)
        self.assertIn("wrp monitors", out)
        self.assertNotIn("Subcommands:", out)


class TestDispatch(unittest.TestCase):
    """Non-help arguments are passed to the command unchanged."""

    def test_passes_args_to_command(self):
        with mock.patch("matuwrap.commands.sunshine.run", return_value=0) as run:
            code, _ = _run("sunshine", "logs", "100")
        self.assertEqual(code, 0)
        run.assert_called_once_with("logs", "100")

    def test_passes_no_args(self):
        with mock.patch("matuwrap.commands.audio.run", return_value=0) as run:
            _run("audio")
        run.assert_called_once_with()

    def test_returns_command_exit_code(self):
        with mock.patch("matuwrap.commands.monitors.run", return_value=3):
            code, _ = _run("monitors")
        self.assertEqual(code, 3)

    def test_hex_color_and_negative_numbers_pass_through(self):
        with mock.patch("matuwrap.commands.hue.run", return_value=0) as run:
            _run("hue", "color", "1", "#ff00aa")
            _run("hue", "brightness", "1", "-5")
        run.assert_any_call("color", "1", "#ff00aa")
        run.assert_any_call("brightness", "1", "-5")

    def test_unknown_command_fails(self):
        code, out = _run("nope")
        self.assertEqual(code, 1)
        self.assertIn("nope", out)
        self.assertIn("wrp --help", out)



def _modules_after(code: str) -> set[str]:
    """Run code in a fresh interpreter and return the modules it imported."""
    script = f"import sys\n{code}\nprint(' '.join(sys.modules), file=sys.stderr)"
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=True)
    return set(result.stderr.split())


class TestLazyImports(unittest.TestCase):
    """Running one command must not import the others (startup time)."""

    def test_command_imports_only_itself(self):
        modules = _modules_after("from matuwrap import cli; cli.main(['monitors', '-h'])")
        self.assertIn("matuwrap.commands.monitors", modules)
        self.assertNotIn("matuwrap.commands.hue", modules)
        self.assertNotIn("requests", modules)

    def test_get_colors_skips_rich(self):
        """The shell prompt calls get_colors; it prints plain text, so rich must not load."""
        modules = _modules_after("from matuwrap import cli; cli.main(['get_colors'])")
        self.assertIn("matuwrap.commands.get_colors", modules)
        self.assertNotIn("rich", modules)
        self.assertNotIn("matuwrap.core.theme", modules)

    def test_get_colors_json_piped_skips_rich(self):
        """Scripts read `get_colors --json`; rich loads only for a terminal."""
        modules = _modules_after("from matuwrap import cli; cli.main(['get_colors', '--json'])")
        self.assertIn("matuwrap.commands.get_colors", modules)
        self.assertNotIn("rich", modules)

    def test_overview_help_skips_requests(self):
        """`wrp -h` imports every command for its metadata; hue's HTTP client stays unloaded."""
        modules = _modules_after("from matuwrap import cli; cli.main(['-h'])")
        self.assertIn("matuwrap.commands.hue", modules)
        self.assertNotIn("requests", modules)

    def test_core_import_skips_theme(self):
        modules = _modules_after("import matuwrap.core.colors")
        self.assertNotIn("matuwrap.core.theme", modules)
        self.assertNotIn("rich", modules)

    def test_package_import_skips_metadata_lookup(self):
        modules = _modules_after("import matuwrap")
        self.assertNotIn("importlib.metadata", modules)

    def test_version_still_available(self):
        from importlib.metadata import version

        import matuwrap

        self.assertEqual(matuwrap.__version__, version("matuwrap"))

    def test_module_without_command_is_not_a_command(self):
        with mock.patch.object(cli, "_command_names", return_value=["helper"]), \
                mock.patch.object(cli.importlib, "import_module", return_value=object()):
            code, out = _run("helper")
        self.assertEqual(code, 1)
        self.assertIn("Unknown command", out)

if __name__ == "__main__":
    unittest.main()
