"""Run `python -m examples.minimal_agent show` or `ask` from the repo root."""

import argparse
import asyncio
import io
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sdk" / "python"))
from memory_for_skydive import Memory


class ToyDesktop:
    screen = "Blank desktop"

    def capture(self):
        image = Image.new("RGB", (900, 200), "white")
        font = ImageFont.load_default(size=42)
        ImageDraw.Draw(image).text((30, 70), self.screen, fill="black", font=font)
        buffer = io.BytesIO()
        image.save(buffer, "JPEG")
        return buffer.getvalue()

    async def plan_and_act(self, task, private_hint):
        if task.startswith("What"):
            match = re.search(r"Cedar[^$\n]{0,80}\$\d+\.\d{2}", private_hint, re.I)
            return match.group() if match else "I don't know the rate."
        for page in ("Meeting rooms", "Cedar room: $18.50 per hour"):
            self.screen = page
            await asyncio.sleep(1.1)
        self.screen = "Room list closed"
        return "Viewed the meeting room rates and closed the list."


async def run(memory, desktop, task):
    hint = await memory.recall(task)
    samples = []

    async def sample():
        while True:
            await asyncio.sleep(2)
            samples.append(desktop.capture())

    sampler = asyncio.create_task(sample())
    outcome = "Task interrupted."
    try:
        outcome = await desktop.plan_and_act(task, private_hint=hint)
        return outcome
    finally:
        sampler.cancel()
        await asyncio.gather(sampler, return_exceptions=True)
        memory.save(task, outcome, samples, final=desktop.capture())


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("show", "ask"))
    tasks = {"show": "View the meeting room rates and close the list.",
             "ask": "What was the hourly rate for the Cedar room?"}
    task = tasks[parser.parse_args().action]
    async with Memory(os.environ["MIRIX_USER"]) as memory:
        print(await run(memory, ToyDesktop(), task))
        print("Write:", await memory.flush())


if __name__ == "__main__":
    asyncio.run(main())
