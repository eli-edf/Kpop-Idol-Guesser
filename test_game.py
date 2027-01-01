"""Unit tests for the game logic and idol data.

Run them with: python3 -m unittest -v
"""

import datetime
import json
import os
import random
import struct
import tempfile
import unittest
import zlib

import images
from daily import get_daily_idol
from display import category_box, describe, format_value
from game import (
    CATEGORIES,
    POSITION_ORDER,
    compare_birthday,
    compare_guess,
    compare_numeric,
    compare_position,
    find_idol,
    is_unknown,
    normalize_positions,
    suggest_idols,
)
from idols import IDOLS


class TestBirthdayComparison(unittest.TestCase):
    def test_same_birthday_is_correct(self):
        self.assertEqual(compare_birthday("May 16", "May 16"), "correct")

    def test_earlier_target_is_higher(self):
        # January 1 is the highest date, so the answer is higher.
        self.assertEqual(compare_birthday("December 31", "January 1"), "higher")

    def test_later_target_is_lower(self):
        # December 31 is the lowest date, so the answer is lower.
        self.assertEqual(compare_birthday("January 1", "December 31"), "lower")

    def test_unknown_birthday_has_no_direction(self):
        self.assertEqual(compare_birthday("unknown", "May 16"), "unknown")
        self.assertEqual(compare_birthday("May 16", "unknown"), "unknown")
        self.assertEqual(compare_birthday("", "May 16"), "unknown")

    def test_malformed_birthday_is_unknown(self):
        self.assertEqual(compare_birthday("not a date", "May 16"), "unknown")


class TestPositionComparison(unittest.TestCase):
    def test_full_match_is_correct(self):
        # The input order is different, but both contain the same roles.
        result, parts = compare_position(["maknae", "vocalist"], ["vocalist", "maknae"])
        self.assertEqual(result, "correct")
        self.assertEqual(parts, ["vocalist", "maknae"])

    def test_partial_match_lists_only_correct_roles(self):
        result, parts = compare_position(
            ["leader", "vocalist", "dancer"],
            ["vocalist", "dancer", "maknae"],
        )
        self.assertEqual(result, "partial")
        self.assertEqual(parts, ["vocalist", "dancer"])

    def test_no_match_is_wrong(self):
        result, parts = compare_position(["rapper"], ["vocalist"])
        self.assertEqual(result, "wrong")
        self.assertEqual(parts, [])

    def test_unknown_positions_are_unknown(self):
        self.assertEqual(compare_position("unknown", ["vocalist"]), ("unknown", []))
        self.assertEqual(compare_position([], ["vocalist"]), ("unknown", []))
        self.assertEqual(compare_position(None, None), ("unknown", []))

    def test_role_aliases_are_normalized(self):
        result, parts = compare_position(
            ["main vocalist", "lead rapper"],
            ["vocalist", "rapper"],
        )
        self.assertEqual(result, "correct")
        self.assertEqual(parts, ["vocalist", "rapper"])

    def test_positions_use_canonical_order(self):
        roles = ["maknae", "visual", "leader", "rapper", "dancer", "vocalist"]
        self.assertEqual(normalize_positions(roles), POSITION_ORDER)


class TestUnknownHandling(unittest.TestCase):
    def test_unknown_values_are_detected(self):
        for value in (None, "", "unknown", " N/A ", "none", "?", [], ["unknown", ""]):
            self.assertTrue(is_unknown(value), value)

    def test_real_values_are_not_unknown(self):
        for value in ("Female", ["vocalist"], 0, 30):
            self.assertFalse(is_unknown(value), value)

    def test_numeric_comparison_with_unknown_values(self):
        self.assertEqual(compare_numeric(30, "unknown"), "unknown")
        self.assertEqual(compare_numeric(None, 30), "unknown")
        self.assertEqual(compare_numeric("not a number", 30), "unknown")

    def test_numeric_comparison_direction(self):
        self.assertEqual(compare_numeric(30, 40), "higher")
        self.assertEqual(compare_numeric(40, 30), "lower")
        self.assertEqual(compare_numeric(30, 30), "correct")


class TestFullCompareGuess(unittest.TestCase):
    def test_every_category_row(self):
        guess = {
            "gender": "Female",
            "age": 30,
            "height": 160,
            "group": "Test Group",
            "debut_year": 2010,
            "birthday": "January 10",
            "company": "Company A",
            "animal": "unknown",
            "born_in": "South Korea",
            "position": ["maknae", "vocalist"],
        }
        target = {
            "gender": "Female",
            "age": 32,
            "height": 170,
            "group": "Test Group",
            "debut_year": 2012,
            "birthday": "February 10",
            "company": "Company B",
            "animal": "Cat",
            "born_in": "South Korea",
            "position": ["leader", "vocalist"],
        }

        rows = compare_guess(guess, target)

        expected = [
            {"field": "gender", "value": "Female", "result": "correct", "correct_parts": []},
            {"field": "age", "value": 30, "result": "higher", "correct_parts": []},
            {"field": "height", "value": 160, "result": "higher", "correct_parts": []},
            {"field": "group", "value": "Test Group", "result": "correct", "correct_parts": []},
            {"field": "debut_year", "value": 2010, "result": "higher", "correct_parts": []},
            {"field": "birthday", "value": "January 10", "result": "lower", "correct_parts": []},
            {"field": "company", "value": "Company A", "result": "wrong", "correct_parts": []},
            {"field": "animal", "value": "unknown", "result": "unknown", "correct_parts": []},
            {"field": "born_in", "value": "South Korea", "result": "correct", "correct_parts": []},
            {
                "field": "position",
                "value": ["vocalist", "maknae"],
                "result": "partial",
                "correct_parts": ["vocalist"],
            },
        ]

        self.assertEqual(rows, expected)
        self.assertEqual([row["field"] for row in rows], CATEGORIES)


class TestFuzzyMatching(unittest.TestCase):
    def test_exact_and_case_insensitive_match(self):
        self.assertEqual(find_idol("Jungkook")["name"], "Jungkook")
        self.assertEqual(find_idol("jungkook")["name"], "Jungkook")

    def test_close_spelling_matches(self):
        self.assertEqual(find_idol("Jungkookk")["name"], "Jungkook")

    def test_alias_matches(self):
        self.assertEqual(find_idol("Rose")["name"], "Rosé")
        self.assertEqual(find_idol("G Dragon")["name"], "G-Dragon")

    def test_real_name_beats_another_idols_alias(self):
        # Han from Stray Kids has the alias "Jisung", but NCT also has a
        # member whose real stage name is Jisung.
        self.assertEqual(find_idol("Jisung")["name"], "Jisung")
        self.assertEqual(find_idol("Mark")["name"], "Mark")
        self.assertEqual(find_idol("Doyoung")["name"], "Doyoung")
        self.assertEqual(find_idol("Yujin")["name"], "Yujin")

    def test_unknown_name_returns_none(self):
        self.assertIsNone(find_idol("zzzzzz"))

    def test_ambiguous_prefix_waits_for_autocomplete(self):
        # "jung" can mean Jungkook or J-Hope's real name, so no single match.
        self.assertIsNone(find_idol("jung"))

    def test_autocomplete_suggestions(self):
        self.assertIn("Jungkook", suggest_idols("jung"))
        self.assertIn("Jungwon", suggest_idols("jung"))
        self.assertIn("Rosé", suggest_idols("ros"))
        self.assertEqual(suggest_idols(""), [])


class TestIdolData(unittest.TestCase):
    def test_every_idol_has_required_fields_and_source(self):
        required = {
            "name",
            "gender",
            "age",
            "height",
            "group",
            "debut_year",
            "birthday",
            "company",
            "animal",
            "born_in",
            "position",
            "source",
        }
        for idol in IDOLS:
            self.assertTrue(required.issubset(idol.keys()), idol["name"])
            self.assertTrue(str(idol["source"]).strip(), idol["name"])

    def test_positions_are_normalized_and_ordered(self):
        for idol in IDOLS:
            positions = idol["position"]
            self.assertEqual(len(positions), len(set(positions)), idol["name"])
            self.assertTrue(set(positions).issubset(POSITION_ORDER), idol["name"])
            self.assertEqual(
                positions,
                [position for position in POSITION_ORDER if position in positions],
                idol["name"],
            )

    def test_there_are_at_least_150_idols(self):
        self.assertGreaterEqual(len(IDOLS), 150)

    def test_popular_groups_have_their_full_current_lineup(self):
        expected_group_sizes = {
            "BTS": 7,
            "BLACKPINK": 4,
            "Girls' Generation": 8,
            "TWICE": 9,
            "SEVENTEEN": 13,
            "NCT": 19,
            "Stray Kids": 8,
            "ATEEZ": 8,
            "ENHYPEN": 7,
            "TOMORROW X TOGETHER": 5,
            "NewJeans": 5,
            "aespa": 4,
        }

        actual_group_sizes = {}
        for idol in IDOLS:
            group = idol["group"]
            actual_group_sizes[group] = actual_group_sizes.get(group, 0) + 1

        for group, size in expected_group_sizes.items():
            self.assertEqual(actual_group_sizes.get(group), size, group)

        # Every group in the database should contain at least one member.
        for group, size in actual_group_sizes.items():
            self.assertGreaterEqual(size, 1, group)

    def test_idol_names_are_unique(self):
        names = [idol["name"] for idol in IDOLS]
        self.assertEqual(len(names), len(set(names)))


class TestDailyIdol(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.state_file = os.path.join(self.folder.name, "daily.json")
        self.today = datetime.date(2026, 12, 4)

    def tearDown(self):
        self.folder.cleanup()

    def test_same_day_returns_saved_idol(self):
        first = get_daily_idol(
            today=self.today,
            state_file=self.state_file,
            idols=IDOLS,
            rng=random.Random(1),
        )
        second = get_daily_idol(
            today=self.today,
            state_file=self.state_file,
            idols=IDOLS,
            rng=random.Random(2),
        )
        self.assertEqual(first["name"], second["name"])
        self.assertTrue(os.path.exists(self.state_file))

    def test_new_day_picks_a_different_idol(self):
        first = get_daily_idol(
            today=self.today,
            state_file=self.state_file,
            idols=IDOLS,
            rng=random.Random(1),
        )
        second = get_daily_idol(
            today=self.today + datetime.timedelta(days=1),
            state_file=self.state_file,
            idols=IDOLS,
            rng=random.Random(1),
        )
        self.assertNotEqual(first["name"], second["name"])

    def test_broken_state_file_is_replaced(self):
        with open(self.state_file, "w", encoding="utf-8") as state_file:
            state_file.write("not valid json")

        idol = get_daily_idol(
            today=self.today,
            state_file=self.state_file,
            idols=IDOLS,
            rng=random.Random(1),
        )
        self.assertIsNotNone(idol)

        with open(self.state_file, "r", encoding="utf-8") as state_file:
            state = json.load(state_file)
        self.assertEqual(state["date"], "2026-12-04")


class TestImageDisplay(unittest.TestCase):
    def test_slugify_makes_safe_file_names(self):
        self.assertEqual(images.slugify("Rosé"), "rose")
        self.assertEqual(images.slugify("D.O."), "d-o")
        self.assertEqual(images.slugify("G-Dragon"), "g-dragon")
        self.assertEqual(images.slugify("I.N"), "i-n")

    def test_missing_image_returns_none(self):
        self.assertIsNone(images.render_image("/tmp/does-not-exist.png"))

    def test_every_idol_has_a_photo_and_source(self):
        sources_path = os.path.join(images.IMAGE_DIR, "SOURCES.json")
        with open(sources_path, "r", encoding="utf-8") as sources_file:
            sources = json.load(sources_file)["images"]

        for idol in IDOLS:
            name = idol["name"]
            self.assertTrue(os.path.exists(images.image_path(idol)), name)
            self.assertIn(name, sources)
            self.assertTrue(sources[name]["license"], name)

    def test_tiny_png_can_be_read_and_rendered(self):
        # Build a small 2x2 red/green PNG in memory for the decoder test.
        def chunk(kind, data):
            return (
                struct.pack(">I", len(data))
                + kind
                + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            )

        width = height = 2
        raw_rows = b"".join(
            b"\x00" + bytes([255, 0, 0, 0, 255, 0]) for _ in range(height)
        )
        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw_rows))
            + chunk(b"IEND", b"")
        )

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as image_file:
            image_file.write(png)
            path = image_file.name

        try:
            loaded_width, loaded_height, rows = images.load_png(path)
            self.assertEqual((loaded_width, loaded_height), (2, 2))
            self.assertEqual(rows[0][0], (255, 0, 0))
            self.assertEqual(rows[0][1], (0, 255, 0))

            lines = images.render_image(path, width=8, color=False)
            self.assertTrue(lines)
        finally:
            os.remove(path)


class TestDisplayText(unittest.TestCase):
    def test_position_values_are_title_cased(self):
        self.assertEqual(format_value(["vocalist", "maknae"]), "Vocalist, Maknae")

    def test_partial_hint_lists_correct_roles(self):
        row = {"result": "partial", "correct_parts": ["vocalist", "dancer"]}
        self.assertEqual(describe(row), "correct: Vocalist, Dancer")

    def test_category_box_has_a_border(self):
        row = {
            "field": "age",
            "value": 30,
            "result": "higher",
            "correct_parts": [],
        }
        lines = category_box(row)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("\u250c"))
        self.assertTrue(lines[-1].endswith("\u2518"))


if __name__ == "__main__":
    unittest.main()
