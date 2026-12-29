"""wrp get_colors --json: plain JSON for scripts, highlighted swatches in a terminal."""

import io
import json
import re
import unittest
from contextlib import redirect_stdout
from unittest import mock

from matuwrap.commands import get_colors

PALETTE = {"surface": "#131313", "primary": "#ffb596", "on_primary": "#581e00"}
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class _Tty(io.StringIO):
    def isatty(self) -> bool:
        return True


class TestJson(unittest.TestCase):
    def _run(self, *args, palette=PALETTE, stdout=None):
        out = stdout or io.StringIO()
        with mock.patch.object(get_colors, "get_cached_colors", return_value=palette), redirect_stdout(out):
            code = get_colors.run(*args)
        return code, out.getvalue()

    def test_piped_output_is_sorted_plain_json(self):
        code, out = self._run("--json")
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b[", out)
        self.assertEqual(json.loads(out), PALETTE)
        self.assertEqual(list(json.loads(out)), sorted(PALETTE))

    def test_json_word_alias(self):
        self.assertEqual(self._run("json")[0], 0)

    def test_no_palette_fails_quietly(self):
        code, out = self._run("--json", palette=None)
        self.assertEqual((code, out), (1, ""))

    def test_terminal_output_has_swatches_and_stays_valid_json(self):
        from matuwrap.core.theme import console
        with console.capture() as cap:
            code, _ = self._run("--json", stdout=_Tty())
        styled = cap.get()
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(_ANSI.sub("", styled)), PALETTE)
        # every value is drawn on its own color as background
        if console.color_system == "truecolor":
            self.assertIn("48;2;255;181;150m#ffb596", styled)

    def test_readable_text_color(self):
        self.assertEqual(get_colors._readable_on("#131313"), "#ffffff")
        self.assertEqual(get_colors._readable_on("#ffb596"), "#000000")
