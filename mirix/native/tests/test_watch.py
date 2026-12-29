import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

os.environ["WATCH_DIR"] = tempfile.mkdtemp()
os.environ["MIRIX_API_KEY"] = "mock-client"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mirix_watch as watch

NOTICE = ["Halden Lab - weekly notice", "Group meeting: Thursday, 3:00 PM, room B204 (second floor)",
          "Presenter: Mirela, on retrieval evaluation", "Cluster maintenance: offline Saturday 6:00-11:00 AM"]
UPDATED = [NOTICE[0], "Group meeting: Friday, 10:00 AM, room C110 (first floor)", *NOTICE[2:]]


def screen(lines=NOTICE, clock="4:46 PM", caret=False):
    image = Image.new("RGB", (1440, 900), "white")
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(size=16)
    draw.rectangle((0, 0, 1440, 26), fill="#ddd")
    draw.text((1360, 5), clock, font=font, fill="black")
    for index, line in enumerate(lines):
        draw.text((200, 160 + 30 * index), line, font=font, fill="black")
    if caret:
        draw.rectangle((700, 500, 701, 520), fill="black")
    jpeg = io.BytesIO()
    image.save(jpeg, "JPEG", quality=72)
    return watch.signature(jpeg.getvalue())


class ChangeTests(unittest.TestCase):
    def test_change_inside_a_window_is_kept(self):
        self.assertTrue(watch.changed(screen(), screen(UPDATED)))
        self.assertTrue(watch.changed(screen(), screen([*NOTICE, "New message: lunch moved to 1 PM"])))
        self.assertTrue(watch.changed(screen(), screen(NOTICE[1:])))

    def test_idle_desktop_is_not_kept(self):
        self.assertFalse(watch.changed(screen(), screen()))
        self.assertFalse(watch.changed(screen(), screen(caret=True)))
        self.assertFalse(watch.changed(screen(), screen(clock="12:59 PM")))

    def test_first_frame_and_new_resolution_are_kept(self):
        self.assertTrue(watch.changed(None, screen()))
        self.assertTrue(watch.changed(screen(), screen().resize((800, 500))))


if __name__ == "__main__":
    unittest.main()
