"""Run Freefall's typed CLI with shared planner settings and X11 dry-run capture."""

import os
import subprocess
import sys

from freefall import cli, mirix
from freefall.capture import displays
from freefall.types import DisplayGeometry


def x11_displays():
    import mss

    with mss.MSS() as screen:
        return [
            DisplayGeometry(index, monitor["left"], monitor["top"], monitor["width"], monitor["height"],
                            scale=1, is_main=index == 1)
            for index, monitor in enumerate(screen.monitors[1:], 1)
        ]


def x11_cursor():
    output = subprocess.check_output(["xdotool", "getmouselocation", "--shell"], text=True)
    position = dict(line.split("=", 1) for line in output.splitlines())
    return int(position["X"]), int(position["Y"])


def main():
    args = sys.argv[1:]
    if sys.platform == "linux":
        displays.list_displays = x11_displays
        displays.cursor_position = x11_cursor
        args.extend(["--dry-run", "--no-tap"])

    configured_memory = mirix.configured_memory

    def with_settings(data_dir):
        memory = configured_memory(data_dir)
        memory.router = os.environ["MIRIX_ROUTER"]
        memory.read = os.environ["MIRIX_READ"]
        memory.shift = float(os.environ["MIRIX_TIME_SHIFT_HOURS"])
        return memory

    mirix.configured_memory = with_settings
    return cli.main(args)


if __name__ == "__main__":
    sys.exit(main())
