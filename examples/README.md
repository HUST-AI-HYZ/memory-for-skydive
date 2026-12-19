# Two-day scenarios

[cases.json](cases.json) contains six manual exercises: a screen fact, a stated habit, a correction, two apps, current versus old information, and a changing public site. The [pages](pages/) are synthetic. No script executes the setup text. Use a disposable desktop, do each `setup` yourself, then give the assistant only `say`. For each inner list in `expect`, look for at least one alternative in the answer. Check file creation and the live site manually. The live case requires internet access and your own day-one record.

## Try c1 with the built-in version

1. Complete the main setup. In `.env`, choose a new `MIRIX_USER`. Use an empty `OPENSKYDIVE_HOME` for each day, e.g. `OPENSKYDIVE_HOME="$PWD/.local/day1" TIME_SHIFT_HOURS=-24 ./run.sh`. The shift backdates memory timestamps, not the system clock.
2. Put [gpu_pricing.html](pages/gpu_pricing.html) on the desktop. Ask the day-one question about the **A100**. Wait for a successful `write` in that profile's `longterm_log.jsonl` before stopping the console. Close Firefox and move the test copy off the desktop.
3. Keep the same MIRIX user and run `OPENSKYDIVE_HOME="$PWD/.local/day2" ./run.sh`. Ask the first day-two question with no price table visible. Look for **$2.60 per GPU-hour and 120 free hours per lab per month** and a `recall` entry with search hits. Check that it did not reopen the page. The unrelated Mousepad request should not trigger recall.

For watch-along, show the page until the panel reports a completed write, close it, then search for `H100`. Watch-along cannot capture a spoken preference unless it appears on screen.
