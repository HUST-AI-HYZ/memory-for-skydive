#!/usr/bin/env bash
# Settings of this desk: theme, panel with three buttons, browser, mail account; no way to start a command.
set -euo pipefail
D=/root/.desk; H=/home/$DESK_USER; HERE=$D/loop/world/desktop; X=$H/.config/xfce4/xfconf/xfce-perchannel-xml
bash $D/setup/configure_user.sh; sed -i '/unset LD_PRELOAD/d' /usr/local/bin/firefox-esr; rm -f $H/.config/xfce4/terminal/terminalrc /usr/local/bin/df /usr/bin/sudo $H/.config/xfce4/helpers.rc; rmdir $H/.config/xfce4/terminal
sed -i 's#xfce-teal\.jpg#xfce-blue.jpg#; s#<property name="desktop-icons" type="empty">#<property name="desktop-menu" type="empty"><property name="show" type="bool" value="false"/></property><property name="windowlist-menu" type="empty"><property name="show" type="bool" value="false"/></property><property name="desktop-icons" type="empty">#' $X/xfce4-desktop.xml
mkdir -p /etc/firefox/policies /etc/thunderbird/policies /usr/lib/firefox-esr/distribution; python3 $HERE/policies-firefox.py >/etc/firefox/policies/policies.json; cp /etc/firefox/policies/policies.json /usr/lib/firefox-esr/distribution/policies.json; cp $D/setup/policies-thunderbird.json /etc/thunderbird/policies/policies.json
printf 'pref("general.config.filename", "thunderbird.cfg");\npref("general.config.obscure_value", 0);\npref("general.config.sandbox_enabled", false);\n' >/usr/lib/thunderbird/defaults/pref/autoconfig.js; cp $HERE/thunderbird.cfg /usr/lib/thunderbird/thunderbird.cfg
cat >>$H/.mozilla/firefox/$DESK_USER/user.js <<'C'
user_pref("image.animation_mode", "none");
user_pref("ui.prefersReducedMotion", 1);
user_pref("media.peerconnection.enabled", false);
user_pref("dom.serviceWorkers.enabled", false);
user_pref("dom.push.enabled", false);
user_pref("geo.enabled", false);
user_pref("browser.urlbar.trimHttps", true);
user_pref("browser.formfill.enable", false);
C
echo "user_pref(\"network.dns.localDomains\", \"${DESK_HOSTS// /,}\");" >>$H/.mozilla/firefox/$DESK_USER/user.js      # its sites stand on this machine. Without this a lookup for IPv4 alone finds nothing where only the loopback is there
printf 'user_pref("signon.rememberSignons", true);\n' >>$H/.thunderbird/$DESK_USER/user.js
cat >>$H/.config/mimeapps.list <<'C'
application/vnd.oasis.opendocument.spreadsheet=libreoffice-calc.desktop
application/vnd.oasis.opendocument.text=libreoffice-writer.desktop
application/vnd.oasis.opendocument.presentation=libreoffice-impress.desktop
application/pdf=firefox-esr.desktop
image/png=org.xfce.ristretto.desktop
image/jpeg=org.xfce.ristretto.desktop
C
# Writer and Calc do not finish words: Enter would take a proposal that nobody has asked for
sed -i 's#</oor:items>#<item oor:path="/org.openoffice.Office.Writer/AutoFunction/Completion"><prop oor:name="Enable" oor:op="fuse"><value>false</value></prop></item><item oor:path="/org.openoffice.Office.Calc/Input"><prop oor:name="AutoInput" oor:op="fuse"><value>false</value></prop></item></oor:items>#' $H/.config/libreoffice/4/user/registrymodifications.xcu
{ echo "file://$H/Documents Documents"; for f in $DESK_FOLDERS; do echo "file://$H/Documents/$f $f"; done; echo "file:///shared/documents Shared"; } >$H/.config/gtk-3.0/bookmarks
printf '<?xml version="1.0" encoding="UTF-8"?>\n<channel name="ristretto" version="1.0"><property name="window" type="empty"><property name="thumbnails" type="empty"><property name="show" type="bool" value="false"/></property></property><property name="errors" type="empty"><property name="missing-thumbnailer" type="bool" value="false"/></property></channel>\n' >$X/ristretto.xml
# the keys of the window manager (Alt+Tab, Alt+F4, ...) stay, those that start a program go
K=/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml; python3 $HERE/keys.py $K $X/xfce4-keyboard-shortcuts.xml; cp $X/xfce4-keyboard-shortcuts.xml $K
mkdir -p $H/.config/Thunar; printf '<?xml version="1.0" encoding="UTF-8"?>\n<actions/>\n' >$H/.config/Thunar/uca.xml; cp $H/.config/Thunar/uca.xml /etc/xdg/Thunar/uca.xml 2>/dev/null || true
# the panel: menu with the programs only, buttons for files, browser and mail, the open windows, the clock
L=$H/.config/xfce4/panel; n=11; for p in thunar firefox-esr thunderbird; do mkdir -p $L/launcher-$n; cp /usr/share/applications/$p.desktop $L/launcher-$n/$n.desktop; n=$((n + 1)); done
python3 - "$X/xfce4-panel.xml" <<'P'
import re, sys
p = sys.argv[1]; s = open(p).read(); ids = "".join(f'<value type="int" value="{i}"/>' for i in (1, 11, 12, 13, 2, 3, 4, 5))
s = re.sub(r'(<property name="plugin-ids" type="array">).*?(</property>)', lambda m: m[1] + ids + m[2], s, flags=re.S)
s = s.replace('<property name="plugin-2"', "".join(f'<property name="plugin-{i}" type="string" value="launcher"><property name="items" type="array"><value type="string" value="{i}.desktop"/></property></property>' for i in (11, 12, 13)) + '<property name="plugin-2"', 1)
s = s.replace('<property name="button-title" type="string" value="Menu"/>', '<property name="button-title" type="string" value="Menu"/><property name="custom-menu" type="bool" value="true"/><property name="custom-menu-file" type="string" value="/etc/xdg/menus/desk.menu"/>'); open(p, "w").write(s)
P
cat >/etc/xdg/menus/desk.menu <<'C'
<!DOCTYPE Menu PUBLIC "-//freedesktop//DTD Menu 1.0//EN" "http://www.freedesktop.org/standards/menu-spec/1.0/menu.dtd">
<Menu><Name>Programs</Name><DefaultAppDirs/><DefaultDirectoryDirs/><Include><All/></Include></Menu>
C
rm -f /etc/xdg/menus/xfce-applications.menu; cp /etc/xdg/menus/desk.menu /etc/xdg/menus/xfce-applications.menu
for c in xfce4-session-logout xflock4; do printf '#!/bin/sh\nexit 0\n' >/usr/local/bin/$c; chmod 755 /usr/local/bin/$c; done
