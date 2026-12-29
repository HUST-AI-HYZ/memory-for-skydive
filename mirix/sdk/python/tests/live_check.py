"""Opt-in check: python -m sdk.python.tests.live_check (requires Pillow)."""

import asyncio
import io
import re
import tempfile
import uuid

from PIL import Image, ImageDraw, ImageFont

from sdk.python.memory_for_skydive import Memory


def price_table():
    image = Image.new("RGB", (950, 330), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=44)
    draw.rectangle((0, 0, 950, 96), fill="#deecff")
    for row, (name, price) in enumerate([("Meeting room", "Hourly rate"), ("Juniper", "$47.25"), ("Willow", "$32.50")]):
        draw.text((50, 20 + row * 110), name, font=font, fill="black")
        draw.text((550, 20 + row * 110), price, font=font, fill="black")
    output = io.BytesIO()
    image.save(output, "JPEG", quality=95)
    return output.getvalue()


async def main():
    user = "guide-test-" + uuid.uuid4().hex
    print("User:", user, flush=True)
    with tempfile.TemporaryDirectory() as directory:
        async with Memory(user, directory) as memory:
            memory.enqueue("Open the meeting room price table.", "Displayed the price table.", [], price_table())
            status = await memory.flush()
            if status != "processed":
                raise RuntimeError("No processed acknowledgement")
            print("Write:", status, flush=True)
        async with Memory(user, directory) as memory:
            query = "Juniper"
            print("Search:", query, flush=True)
            for attempt in range(12):
                hint = await memory.recall(query)
                fact = re.search(r"Juniper.{0,120}?47\.25", hint, re.IGNORECASE | re.DOTALL)
                if fact:
                    print("Recalled:", fact.group())
                    return
                await asyncio.sleep(5)
            raise RuntimeError("The screenshot-only price was not recalled")


if __name__ == "__main__":
    asyncio.run(main())
