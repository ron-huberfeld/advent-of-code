import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "day1.py"
SPEC = importlib.util.spec_from_file_location("aoc_2026_day1", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"could not load {MODULE_PATH}")
day1 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(day1)


SAMPLE = """\
57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76
"""


class SolveTests(unittest.TestCase):
    def test_official_sample(self):
        self.assertEqual(day1.solve(SAMPLE), 186276)

    def test_rejects_fewer_than_three_unique_ids(self):
        with self.assertRaisesRegex(ValueError, "at least three unique"):
            day1.solve("10\n10\n20\n")

    def test_rejects_malformed_nonempty_line(self):
        with self.assertRaisesRegex(ValueError, "line 2"):
            day1.solve("10\nnot-an-id\n20\n30\n")

    def test_allows_frequency_tie_within_top_three(self):
        text = "1\n1\n1\n1\n2\n2\n2\n3\n3\n3\n4\n"
        self.assertEqual(day1.solve(text), 6)

    def test_rejects_tie_straddling_third_and_fourth(self):
        text = "1\n1\n1\n1\n2\n2\n2\n3\n3\n4\n4\n"
        with self.assertRaisesRegex(ValueError, "ambiguous third place"):
            day1.solve(text)

    def test_handles_crlf_blank_lines_and_no_final_newline(self):
        self.assertEqual(day1.solve("2\r\n2\r\n\r\n3\r\n3\r\n4"), 24)


if __name__ == "__main__":
    unittest.main()
