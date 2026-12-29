#!/usr/bin/env bash
# As on the teacher's Friday: which old mails and which files are looked at on this day (loop/day2/extra.sh, loop/day2/reads.py). And what goes out, with Bcc (outbox.py).
set -euo pipefail
bash /root/.desk/loop/day2/extra.sh
nohup python3 /root/.desk/loop/day2m/outbox.py >/run/desk/outbox.log 2>&1 &
