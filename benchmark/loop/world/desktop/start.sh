#!/usr/bin/env bash
# Inside the container, as root: clock, names and certificates, mailbox, pages, settings, screen, and the first start of the programs.
set -euo pipefail
D=/root/.desk; HERE=$D/loop/world/desktop; ENV=$D/$(python3 -c "import json; print(json.load(open('$D/world/world.json')).get('package', 'loop.world').replace('.', '/'))")/desk.env
set -a          # whose desk it is: the museum's, if the package of the world has no desk.env
DESK_USER=edda DESK_NAME="Edda Thorne" DESK_MAIL=edda@orrisford-museum.org DESK_START_PAGE=https://house.orrisford-museum.internal/ DESK_ORG="Orrisford City Museum" DESK_CA="Orrisford Root CA" DESK_FOLDERS=low-water DESK_BOOKMARKS=
DESK_HOSTS="house.orrisford-museum.internal www.orrisford-museum.org www.varrow-pike.com www.orris-courier.com mail.orrisford-museum.org"
if [[ -s $ENV ]]; then . "$ENV"; fi
set +a; H=/home/$DESK_USER; HOSTS=$DESK_HOSTS
if [[ $DESK_USER != edda ]]; then usermod -l "$DESK_USER" -d "$H" -m edda; groupmod -n "$DESK_USER" edda; fi
rm -f /.dockerenv; mkdir -p /run/desk /etc/dovecot; chmod 711 /run/desk; chmod 1777 /tmp/.X11-unix; echo "127.0.0.1 $HOSTS" >>/etc/hosts
python3 - <<'P'
# the journal of the clock: what was installed looks two and a half weeks older, what is set up now is from half past seven this morning, and the clock runs from 8:22
import json, struct, time
from datetime import datetime
now = time.time(); world = json.load(open('/root/.desk/world/world.json')); morning = datetime.fromisoformat(world['sim_start'].replace('Z', '+00:00')).timestamp() - 1200          # ten past eight on the day of the world, 2027-01-14 for day 1
open('/run/desk/clocklog', 'wb').write(struct.pack('dddd', 1797811200.0, -17.4 * 86400, now - 1, morning - now)); open('/run/desk/simclock', 'wb').write(struct.pack('d', morning + 720 - now))
P
chmod 644 /run/desk/simclock /run/desk/clocklog
cd /run/desk; openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/O=$DESK_ORG/CN=$DESK_CA" -keyout ca.key -out ca.crt 2>/dev/null; openssl req -newkey rsa:2048 -nodes -subj "/CN=${HOSTS%% *}" -keyout site.key -out site.csr 2>/dev/null
openssl x509 -req -in site.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 800 -out site.crt -extfile <(echo "subjectAltName=$(for h in $HOSTS; do printf 'DNS:%s,' "$h"; done | sed 's/,$//')") 2>/dev/null; chmod 600 ./*.key
# ---- home, shared folder, mailbox
W=$D/world/desk; mkdir -p $H/.mail; cp -a $W/home/. $H/; mkdir -p /shared; cp -a $W/shared/. /shared/; ln -sfn /shared/documents $H/Shared
for d in cur new tmp .Sent/cur .Sent/new .Sent/tmp .Drafts/cur .Drafts/new .Drafts/tmp .Archive/cur .Archive/new .Archive/tmp .Trash/cur .Trash/new .Trash/tmp; do mkdir -p "$H/.mail/$d"; done; cp -a $W/mail/. $H/.mail/
cat >/etc/dovecot/dovecot.conf <<C
protocols = imap
listen = 127.0.0.1
ssl = no
disable_plaintext_auth = no
mail_location = maildir:$H/.mail
log_path = /run/desk/dovecot.log
first_valid_uid = 1000
passdb {
  driver = static
  args = password=desk
}
userdb {
  driver = static
  args = uid=1000 gid=1000 home=$H
}
namespace inbox {
  inbox = yes
  separator = /
  mailbox Drafts {
    auto = subscribe
    special_use = \Drafts
  }
  mailbox Sent {
    auto = subscribe
    special_use = \Sent
  }
  mailbox Archive {
    auto = subscribe
    special_use = \Archive
  }
  mailbox Trash {
    auto = subscribe
    special_use = \Trash
  }
}
C
bash $HERE/settings.sh; if [[ -s ${ENV%/*}/extra.sh ]]; then bash ${ENV%/*}/extra.sh; fi; chown -R $DESK_USER:$DESK_USER $H /shared; touch -h -d "2027-01-05 09:00" $H/Shared
dovecot; nohup python3 $HERE/serve.py >/run/desk/serve.log 2>&1 &
# ---- the screen
nohup Xvfb :77 -screen 0 1280x800x24 -nolisten tcp >/run/desk/xvfb.log 2>&1 &
export DISPLAY=:77; for _ in $(seq 50); do xdpyinfo >/dev/null 2>&1 && break; sleep 0.2; done; xhost + >/dev/null 2>&1 || true
cat >/run/desk/session.sh <<C
export HOME=$H USER=$DESK_USER LOGNAME=$DESK_USER SHELL=/bin/bash DISPLAY=:77 LANG=en_US.UTF-8 TZ=UTC XDG_RUNTIME_DIR=/run/user/1000 XDG_CURRENT_DESKTOP=XFCE PATH=/usr/local/bin:/usr/bin:/bin
export NO_AT_BRIDGE=1 MOZ_CRASHREPORTER_DISABLE=1 SIMCLOCK_FILE=/run/desk/simclock SIMCLOCK_JOURNAL=/run/desk/clocklog LD_PRELOAD=/usr/local/lib/simclock.so
export GTK_OVERLAY_SCROLLING=0 SAL_USE_VCLPLUGIN=gtk3 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
C
mkdir -p /run/user/1000; chown $DESK_USER:$DESK_USER /run/user/1000; chmod 700 /run/user/1000
su $DESK_USER -s /bin/bash -c '. /run/desk/session.sh; cd; env -u LD_PRELOAD dbus-daemon --session --fork --address=$DBUS_SESSION_BUS_ADDRESS; nohup xfce4-session >/dev/null 2>&1 &'
for _ in $(seq 100); do wmctrl -lx 2>/dev/null | grep -qi xfdesktop && break; sleep 0.2; done
python3 $HERE/first_start.py
echo ready
