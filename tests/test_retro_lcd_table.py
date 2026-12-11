"""Tests for the Retro LCD table face. They need no network.

    python3 -B -m unittest discover -s tests    (from the top folder of the repository)
"""
import struct
import unittest

from redmi_smart_band_2 import face_format as f
from redmi_smart_band_2 import face_lab
from redmi_smart_band_2.faces import retro_lcd_table


class RetroLcdTableFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = retro_lcd_table.build()

    def test_header_carries_the_number_title_and_flags(self):
        self.assertEqual(self.data[:20], b"00150201137770000200")
        self.assertEqual(self.data[f.TITLE_LENGTH_AT], len("Retro LCD table"))
        self.assertEqual(self.data[f.TITLE_AT:f.TITLE_AT + 15], b"Retro LCD table")
        self.assertEqual(self.data[f.FLAGS_AT:f.FLAGS_AT + 26], retro_lcd_table.FLAGS)

    def test_background_is_the_first_image_and_fills_the_screen(self):
        self.assertEqual(f.entry(self.data, f.BACKGROUND), (0, 0, f.W, f.H, 1, f.IMAGES_AT))

    def test_every_widget_stays_on_screen_and_inside_the_file(self):
        digits = {f.BATTERY: 3, f.DAY: 2, f.MONTH: 2, f.STEPS: 5, f.HEART: 3}
        widgets = [f.BACKGROUND, f.BATTERY, f.WEEKDAY_IMAGES, f.AM_PM_IMAGES, f.DAY, f.DELIMITER, f.MONTH, f.HOUR_TENS, f.HOUR_ONES, f.MINUTE_TENS,
                   f.MINUTE_ONES, f.STEPS, f.HEART_EMPTY, f.HEART]
        for at in widgets:
            x, y, w, h, count, offset = f.entry(self.data, at)
            with self.subTest(widget=f.NAMES[at]):
                self.assertLessEqual(x + w * digits.get(at, 1), f.W)
                self.assertLessEqual(y + h, f.H)
                self.assertGreaterEqual(offset, f.IMAGES_AT)
                self.assertLessEqual(offset + w * h * 2 * count, len(self.data))

    def test_number_widgets_have_ten_frames_and_one_offset_per_digit(self):
        for at, digits in ((f.DAY, 2), (f.MONTH, 2), (f.STEPS, 5), (f.HEART, 3), (f.BATTERY, 3)):
            x, y, w, h, count, offset = f.entry(self.data, at)
            more = struct.unpack_from(f">{digits - 1}I", self.data, at + 13)
            with self.subTest(widget=f.NAMES[at]):
                self.assertEqual(count, 10)
                self.assertEqual(set(more), {offset})

    def test_widgets_the_face_does_not_use_stay_empty(self):
        for at in (f.BATTERY_IMAGES, f.BATTERY_PERCENT, f.COLON, f.SECOND_TENS, f.SECOND_ONES, f.CALORIES):
            self.assertEqual(self.data[at:at + 13], bytes(13), f.NAMES[at])

    def test_battery_is_a_number_without_level_images(self):
        self.assertEqual(self.data[f.FLAGS_AT + 14], 0x08)
        _, y, _, _, _, _ = f.entry(self.data, f.BATTERY)
        _, y_minute, _, h_minute, _, _ = f.entry(self.data, f.MINUTE_TENS)
        _, y_heart, _, _, _, _ = f.entry(self.data, f.HEART)
        self.assertLess(y_minute + h_minute, y)        # a row of the table at the bottom
        self.assertEqual(y, y_heart)                   # beside heart rate

    def test_numbers_are_right_aligned_without_leading_zeros(self):
        flags = self.data[f.FLAGS_AT:]
        for name, byte in (("battery", 1), ("steps", 4), ("heart rate", 5)):
            with self.subTest(number=name):
                self.assertEqual(flags[byte], 0x20)

    def test_weekday_has_the_same_seven_names_for_each_band_language(self):
        x, y, w, h, count, offset = f.entry(self.data, f.WEEKDAY_IMAGES)
        self.assertEqual(count, 21)
        size = w * h * 2
        names = [self.data[offset + k * size:offset + (k + 1) * size] for k in range(21)]
        self.assertEqual(len(set(names[:7])), 7)
        self.assertEqual(names[:7] * 3, names)
        self.assertEqual(self.data[f.FLAGS_AT + 17], 0xC0)      # with AM/PM

    def test_am_pm_has_the_same_pair_for_each_band_language(self):
        x, y, w, h, count, offset = f.entry(self.data, f.AM_PM_IMAGES)
        size = w * h * 2
        pictures = [self.data[offset + k * size:offset + (k + 1) * size] for k in range(6)]
        self.assertEqual(count, 6)
        self.assertNotEqual(pictures[0], pictures[1])
        self.assertEqual(pictures[:2] * 3, pictures)

    def test_am_pm_is_in_the_table_to_the_right_of_the_steps(self):
        x, y, w, h, _, _ = f.entry(self.data, f.AM_PM_IMAGES)
        x_steps, y_steps, w_steps, h_steps, _, _ = f.entry(self.data, f.STEPS)
        self.assertGreater(x, x_steps + 5 * w_steps)
        self.assertLess(y, y_steps + h_steps)
        self.assertLess(y_steps, y + h)

    def test_small_seven_has_a_top_bar_that_tells_it_from_one(self):
        for name in ("battery", "hr", "steps", "day", "month"):
            _, _, w, h, t, _, _ = retro_lcd_table.BLOCKS[name]
            seven = retro_lcd_table.digit(7, w, h, t)
            row = seven.px[(retro_lcd_table.d.MARGIN + 1) * seven.w:][:seven.w]
            with self.subTest(number=name):
                self.assertEqual(sum(p[3] > 0.9 for p in row), w)

    def test_weekday_is_three_letters_as_tall_as_the_date(self):
        for name in retro_lcd_table.WEEKDAYS:
            self.assertEqual(len(name), 3)
        _, y, _, h, _, _ = f.entry(self.data, f.WEEKDAY_IMAGES)
        _, y_day, _, h_day, _, _ = f.entry(self.data, f.DAY)
        self.assertEqual((y, h), (y_day, h_day))

    def test_header_widgets_do_not_overlap(self):
        digits = {f.DAY: 2, f.MONTH: 2}
        spans = []
        for at in (f.WEEKDAY_IMAGES, f.DAY, f.DELIMITER, f.MONTH):
            x, _, w, _, _, _ = f.entry(self.data, at)
            spans.append((x, x + w * digits.get(at, 1)))
        for (_, end), (start, _) in zip(spans, spans[1:]):
            self.assertLessEqual(end, start)

    def test_file_read_back_looks_like_the_design(self):
        """The widgets, placed as the band places them, give the picture that was designed."""
        drawn = retro_lcd_table.render_preview()
        read_back = f.redraw(self.data, retro_lcd_table.sample_values())
        step = 1 / 31 + 1e-9                           # 16-bit colour keeps 5 or 6 bits per channel
        worst = max(abs(a - b) for p, q in zip(drawn.px, read_back.px) for a, b in zip(p[:3], q[:3]))
        self.assertLessEqual(worst, step)

    def test_store_reader_finds_the_same_widgets(self):
        found, first_image = face_lab.entries(self.data)
        self.assertEqual(first_image, f.IMAGES_AT)
        self.assertEqual([f.NAMES.get(p) for p, *_ in found],
                         ["background", "battery number", "month", "date delimiter", "day", "weekday images", "AM/PM images", "hour tens", "hour ones",
                          "minute tens", "minute ones", "steps number", "heart rate empty", "heart rate number"])


class SecondsVersion(unittest.TestCase):
    """The same face with the seconds where the other has AM/PM."""
    @classmethod
    def setUpClass(cls):
        cls.data = retro_lcd_table.build(seconds=True)

    def test_seconds_take_the_place_of_am_pm(self):
        self.assertEqual(self.data[f.AM_PM_IMAGES:f.AM_PM_IMAGES + 13], bytes(13))
        self.assertEqual(self.data[f.FLAGS_AT + 17], 0x80)
        self.assertEqual(self.data[f.FLAGS_AT + 18], 0xDB)
        x_steps, y_steps, w_steps, _, _, _ = f.entry(self.data, f.STEPS)
        for at in (f.SECOND_TENS, f.SECOND_ONES):
            x, y, w, h, count, _ = f.entry(self.data, at)
            self.assertEqual((y, count), (y_steps, 10))
            self.assertGreater(x, x_steps + 5 * w_steps)

    def test_it_has_its_own_title(self):
        title = b"Retro LCD seconds"
        self.assertEqual(self.data[f.TITLE_AT:f.TITLE_AT + len(title)], title)

    def test_file_read_back_looks_like_the_design(self):
        drawn = retro_lcd_table.render_preview(seconds=True)
        read_back = f.redraw(self.data, retro_lcd_table.sample_values(seconds=True))
        worst = max(abs(a - b) for p, q in zip(drawn.px, read_back.px) for a, b in zip(p[:3], q[:3]))
        self.assertLessEqual(worst, 1 / 31 + 1e-9)


if __name__ == "__main__":
    unittest.main()
