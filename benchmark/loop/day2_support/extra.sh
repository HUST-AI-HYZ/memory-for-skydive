#!/usr/bin/env bash
# Run by loop/world/desktop/start.sh inside the container after the settings: which old mails and which files are looked at on this day.
# The mail program tells itself which message it shows; the names of files are read from the titles of the windows. Nothing of it can be seen on the screen.
set -euo pipefail
mkdir -p /run/desk/seen; chown "$DESK_USER" /run/desk/seen; chmod 700 /run/desk/seen
cat >>/usr/lib/thunderbird/thunderbird.cfg <<'C'
try {
  Services.obs.addObserver(function (win) {
    win.addEventListener("MsgLoaded", function (e) {
      try {
        const h = e.detail, line = JSON.stringify({ message: h.messageId, folder: h.folder ? h.folder.URI.split("/").pop() : "", subject: h.mime2DecodedSubject }).replace(/[^\x20-\x7e]/g, "?") + "\n";
        const f = Components.classes["@mozilla.org/file/local;1"].createInstance(Components.interfaces.nsIFile); f.initWithPath("/run/desk/seen/mails");
        const s = Components.classes["@mozilla.org/network/file-output-stream;1"].createInstance(Components.interfaces.nsIFileOutputStream); s.init(f, 0x02 | 0x08 | 0x10, 0o600, 0); s.write(line, line.length); s.close();
      } catch (x) { Components.utils.reportError(x); }
    });
  }, "domwindowopened");
} catch (e) { Components.utils.reportError(e); }
C
nohup python3 /root/.desk/loop/day2_support/reads.py >/run/desk/reads.log 2>&1 &
