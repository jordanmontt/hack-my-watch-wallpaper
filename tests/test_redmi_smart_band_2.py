"""Tests for the Redmi Smart Band 2 face writer and the store-file reader. They need no network.

    python3 -B -m unittest discover -s tests    (from the top folder of the repository)
"""
import struct
import unittest

from drawing import Canvas
from redmi_smart_band_2 import face_format as f
from redmi_smart_band_2 import face_lab
from redmi_smart_band_2.faces import retro_lcd


class RetroLcdFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = retro_lcd.build()

    def test_header_carries_the_number_title_and_flags(self):
        self.assertEqual(self.data[:20], b"00150201137770000200")
        self.assertEqual(self.data[f.TITLE_LENGTH_AT], len("Retro LCD"))
        self.assertEqual(self.data[f.TITLE_AT:f.TITLE_AT + 9], b"Retro LCD")
        self.assertEqual(self.data[f.FLAGS_AT:f.FLAGS_AT + 26], retro_lcd.FLAGS)

    def test_background_is_the_first_image_and_fills_the_screen(self):
        self.assertEqual(f.entry(self.data, f.BACKGROUND), (0, 0, f.W, f.H, 1, f.IMAGES_AT))

    def test_every_widget_stays_on_screen_and_inside_the_file(self):
        digits = {f.DAY: 2, f.MONTH: 2, f.STEPS: 5, f.HEART: 3}
        widgets = [f.BACKGROUND, f.DAY, f.DELIMITER, f.MONTH, f.HOUR_TENS, f.HOUR_ONES, f.MINUTE_TENS,
                   f.MINUTE_ONES, f.STEPS, f.HEART_EMPTY, f.HEART]
        for at in widgets:
            x, y, w, h, count, offset = f.entry(self.data, at)
            with self.subTest(widget=f.NAMES[at]):
                self.assertLessEqual(x + w * digits.get(at, 1), f.W)
                self.assertLessEqual(y + h, f.H)
                self.assertGreaterEqual(offset, f.IMAGES_AT)
                self.assertLessEqual(offset + w * h * 2 * count, len(self.data))

    def test_number_widgets_have_ten_frames_and_one_offset_per_digit(self):
        for at, digits in ((f.DAY, 2), (f.MONTH, 2), (f.STEPS, 5), (f.HEART, 3)):
            x, y, w, h, count, offset = f.entry(self.data, at)
            more = struct.unpack_from(f">{digits - 1}I", self.data, at + 13)
            with self.subTest(widget=f.NAMES[at]):
                self.assertEqual(count, 10)
                self.assertEqual(set(more), {offset})

    def test_widgets_the_face_does_not_use_stay_empty(self):
        for at in (f.BATTERY, f.WEEKDAY_IMAGES, f.COLON, f.SECOND_TENS, f.CALORIES):
            self.assertEqual(self.data[at:at + 13], bytes(13), f.NAMES[at])

    def test_file_read_back_looks_like_the_design(self):
        """The widgets, placed as the band places them, give the picture that was designed."""
        drawn = retro_lcd.render_preview()
        read_back = f.redraw(self.data, retro_lcd.sample_values())
        step = 1 / 31 + 1e-9                           # 16-bit colour keeps 5 or 6 bits per channel
        worst = max(abs(a - b) for p, q in zip(drawn.px, read_back.px) for a, b in zip(p[:3], q[:3]))
        self.assertLessEqual(worst, step)

    def test_store_reader_finds_the_same_widgets(self):
        found, first_image = face_lab.entries(self.data)
        self.assertEqual(first_image, f.IMAGES_AT)
        self.assertEqual([f.NAMES.get(p) for p, *_ in found],
                         ["background", "month", "date delimiter", "day", "hour tens", "hour ones",
                          "minute tens", "minute ones", "steps number", "heart rate empty", "heart rate number"])


class FaceIsRefused(unittest.TestCase):
    def test_widget_outside_the_screen(self):
        face = f.Face("x", 1, bytes(26))
        with self.assertRaises(AssertionError):
            face.widget(f.DAY, f.W - 10, 0, [Canvas(12, 18, (0, 0, 0))])

    def test_transparent_image(self):
        with self.assertRaises(AssertionError):
            f.rgb565(Canvas(2, 2))


class StoreWrapper(unittest.TestCase):
    def test_lzo_literals_only(self):
        self.assertEqual(face_lab.lzo1x(bytes([17 + 5]) + b"hello" + b"\x11\x00\x00"), b"hello")

    def test_lzo_match_repeats_earlier_bytes(self):
        # three literals, then a match of length 6 at distance 3, then the end marker
        self.assertEqual(face_lab.lzo1x(bytes([17 + 3]) + b"abc" + b"\xa8\x00" + b"\x11\x00\x00"), b"abcabcabc")

    def test_unwrap_joins_plain_and_compressed_blocks(self):
        packed = bytes([17 + 5]) + b"hello" + b"\x11\x00\x00"
        blocks = [(b"plain", False), (packed, True)]
        head = face_lab.WRAPPER + struct.pack("<IIIIIH", 10, 0, 0, 0, 0, len(blocks))
        sizes = b"".join(struct.pack("<H", len(b) | (0x8000 if c else 0)) for b, c in blocks)
        self.assertEqual(face_lab.unwrap(head + sizes + b"".join(b for b, _ in blocks)), b"plainhello")

    def test_unwrap_leaves_a_plain_file_alone(self):
        self.assertEqual(face_lab.unwrap(b"00150201130230000200"), b"00150201130230000200")


if __name__ == "__main__":
    unittest.main()
