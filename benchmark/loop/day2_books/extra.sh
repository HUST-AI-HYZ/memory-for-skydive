#!/usr/bin/env bash
# Run by loop/world/desktop/start.sh inside the container after the settings: which old mails and which files are looked at on this day. The program is that of the teacher's Friday.
set -euo pipefail
bash /root/.desk/loop/day2/extra.sh
