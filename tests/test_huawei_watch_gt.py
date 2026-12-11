"""Tests for the Huawei Watch GT 2 face writer and reader, and the drawing they use. No network.

    python3 -B -m unittest discover -s tests    (from the top folder of the repository)
"""
import io
import struct
import unittest
import xml.etree.ElementTree as ET
import zipfile

import drawing as d
from huawei_watch_gt import face_format as f
from huawei_watch_gt.faces import illimani


class Images(unittest.TestCase):
    def test_runs_of_four_or_more_are_compressed_and_shorter_ones_are_not(self):
        c = d.Canvas(7, 1, (10, 20, 30))
        c.px[4] = [0, 0, 0, 0]
        blob = f.encode_image(c)
        words = struct.unpack(f"<{(len(blob) - 8) // 4}I", blob[8:])
        self.assertEqual(words[:3], (f.RUN, 0xFF0A141E, 4))           # four grey pixels: one run
        self.assertEqual(words[3:], (0, 0xFF0A141E, 0xFF0A141E))       # then literals, BGRA in a word

    def test_a_pixel_equal_to_the_escape_word_is_written_as_a_run(self):
        c = d.Canvas(1, 1)
        c.px[0] = [0x45 / 255, 0x67 / 255, 0x89 / 255, 0x23 / 255]
        blob = f.encode_image(c)
        self.assertEqual(struct.unpack("<3I", blob[8:]), (f.RUN, f.RUN, 1))
        self.assertEqual(f.encode_image(f.decode_image(blob)), blob)

    def test_header_carries_magic_format_and_size(self):
        self.assertEqual(f.encode_image(d.Canvas(3, 2))[:8], struct.pack("<HHHH", 0x2345, 0x8888, 3, 2))


class Protobuf(unittest.TestCase):
    def test_fields_read_back(self):
        data = f.pb(1, 300) + f.pb(2, "001") + f.pb(8, 1.5) + f.pb(3, f.pb(1, 0))
        self.assertEqual(f.pb_fields(data), [(1, 300), (2, b"001"), (8, 1.5), (3, b"\x08\x00")])


class IllimaniFace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hwt, cls.face, _ = illimani.build("nevado")
        cls.description, cls.header, cls.elements, cls.images = f.read_hwt(cls.hwt)

    def test_package_is_what_gadgetbridge_looks_for(self):
        z = zipfile.ZipFile(io.BytesIO(self.hwt))
        self.assertEqual(z.read("com.huawei.watchface"), self.face)
        self.assertTrue(z.read("preview/cover.jpg").startswith(b"\x89PNG"))
        root = ET.fromstring(z.read("description.xml"))
        self.assertEqual(root.tag, "HwTheme")
        self.assertEqual(root.findtext("screen"), "HWHD02")
        self.assertEqual(root.findtext("title"), "Illimani nevado")

    def test_header_lengths_and_marker(self):
        self.assertEqual(self.header["version"], 1)
        self.assertEqual(self.header["zero"], 0)
        self.assertEqual(self.header["marker"], f.MARKER)
        self.assertEqual(self.header["table"], 8 * len(self.images))

    def test_images_follow_each_other_after_the_marker(self):
        table = self.face[16 + self.header["layout"]:16 + self.header["layout"] + self.header["table"]]
        pos = len(f.MARKER)
        for k in range(len(self.images)):
            offset, length = struct.unpack("<II", table[k * 8:k * 8 + 8])
            self.assertEqual(offset, pos)
            pos += length
        self.assertEqual(pos, self.header["data"])

    def test_thumbnail_then_full_screen_background(self):
        sizes = [struct.unpack("<HH", b[4:8]) for b in self.images]
        self.assertEqual(sizes[0], (250, 250))
        self.assertEqual(sizes[1], (454, 454))
        self.assertEqual(self.elements[0], (f.IMAGE, {1: "002", 2: 0, 3: 0}))

    def test_every_image_stays_under_the_size_that_crashed_a_gt_2e(self):
        for blob in self.images:
            self.assertLess(len(blob), 690 * 1024)

    def test_time_seconds_and_numbers_are_all_there(self):
        digits = sorted(e[3] for kind, e in self.elements if kind == f.DIGIT)
        texts = sorted(e[8] for kind, e in self.elements if kind == f.TEXT)
        hands = [e[10] for kind, e in self.elements if kind == f.HAND]
        self.assertEqual(digits, [59, 60, 61, 62, 63, 64])
        self.assertEqual(texts, sorted([f.STEPS, f.HEART_RATE, f.TEMPERATURE, f.ALTITUDE]))
        self.assertEqual(hands, [f.SECOND_HAND])

    def test_every_element_names_existing_images_and_stays_on_screen(self):
        for kind, e in self.elements:
            with self.subTest(kind=kind, element=e):
                if kind == f.DIGIT:
                    for n in e["names"][:10]:
                        w, h = struct.unpack("<HH", self.images[int(n) - 1][4:8])
                        self.assertLessEqual(e[1] + w, f.W)
                        self.assertLessEqual(e[2] + h, f.H)
                    self.assertEqual(len(e["names"]), 15)
                if kind == f.TEXT:
                    self.assertLessEqual(e[1] + e[3], f.W)
                    self.assertLessEqual(e[2] + e[4], f.H)
                if kind in (f.IMAGE, f.HAND):
                    self.assertLessEqual(int(e[1]), len(self.images))

    def test_heart_rate_and_temperature_are_centred_as_a_pair(self):
        _, _, elements, images = f.read_hwt(self.hwt)
        drawn = f.redraw(elements, images, {**f.SAMPLE, f.HEART_RATE: 80, f.TEMPERATURE: 20})
        ink = [x for x in range(80, 374) if any(drawn.px[y * f.W + x][0] < 0.3 for y in range(352, 388))]
        self.assertAlmostEqual((ink[0] + ink[-1] + 1) / 2, f.W / 2, delta=2)

    def test_steps_and_feet_are_centred_and_clear_of_the_second_mark(self):
        def ink(steps):                        # (x, y) from the centre, without the black corners
            elements = [e for e in self.elements if e[0] != f.HAND]
            drawn = f.redraw(elements, self.images, {**f.SAMPLE, f.STEPS: steps})
            points = [(x - 226.5, y - 226.5) for y in range(388, 440) for x in range(140, 314)
                      if drawn.px[y * f.W + x][0] < 0.3]
            return [(x, y) for x, y in points if x * x + y * y < 220 ** 2]
        xs = [x for x, _ in ink(8432)]
        self.assertAlmostEqual((min(xs) + max(xs)) / 2, 0, delta=2)
        self.assertLess(max((x * x + y * y) ** 0.5 for x, y in ink(99999)), illimani.MARK_R0 - 5)

    def test_second_mark_turns_around_the_screen_centre(self):
        e = next(e for kind, e in self.elements if kind == f.HAND)
        self.assertEqual((e[2] + e[4] / 2, e[3] + e[5] / 2), (227, 227))
        self.assertEqual((e[8], e[9]), (0.0, 360.0))

    def test_basic_face_has_only_background_and_time(self):
        _, _, elements, _ = f.read_hwt(illimani.build("nevado", basic=True)[0])
        self.assertEqual([kind for kind, _ in elements], [f.IMAGE] + [f.DIGIT] * 4)


class Drawing(unittest.TestCase):
    def test_fill_covers_a_polygon_by_its_area(self):
        c = d.Canvas(20, 20)
        d.fill(c, [(2.5, 2.5), (12.5, 2.5), (12.5, 7.5), (2.5, 7.5)], (0, 0, 0))
        self.assertAlmostEqual(sum(p[3] for p in c.px), 50, delta=0.5)

    def test_inner_contour_is_a_hole(self):
        c = d.Canvas(30, 30)
        d.fill(c, [[d.circle(15, 15, 12, 64), d.circle(15, 15, 6, 64)]], (0, 0, 0))
        self.assertEqual(c.px[15 * 30 + 15][3], 0)
        self.assertGreater(c.px[15 * 30 + 24][3], 0.99)


if __name__ == "__main__":
    unittest.main()
