#!/usr/bin/env bash
# Settings of the persona's desktop: theme, panel, browser and mail account. No first-run pages, no network services.
set -eu
# whose desk it is: DESK_USER (account), DESK_NAME, DESK_MAIL, DESK_START_PAGE; without them it is Lin's
U=${DESK_USER:-lin}; NAME=${DESK_NAME:-Lin Chen}; MAIL=${DESK_MAIL:-lin.chen@alderwood-lab.org}; H=/home/$U; X=$H/.config/xfce4/xfconf/xfce-perchannel-xml; mkdir -p "$X" $H/.config/xfce4/terminal $H/.mozilla/firefox/$U $H/.thunderbird/$U $H/.config/gtk-3.0
cat >$X/xsettings.xml <<'D'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xsettings" version="1.0"><property name="Net" type="empty"><property name="ThemeName" type="string" value="Greybird"/><property name="IconThemeName" type="string" value="elementary-xfce"/></property>
<property name="Gtk" type="empty"><property name="FontName" type="string" value="Noto Sans 10"/><property name="MonospaceFontName" type="string" value="DejaVu Sans Mono 11"/></property>
<property name="Xft" type="empty"><property name="Antialias" type="int" value="1"/><property name="Hinting" type="int" value="1"/><property name="HintStyle" type="string" value="hintslight"/><property name="RGBA" type="string" value="none"/></property></channel>
D
cat >$X/xfwm4.xml <<'D'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0"><property name="general" type="empty"><property name="theme" type="string" value="Greybird"/><property name="title_font" type="string" value="Noto Sans Bold 10"/>
<property name="use_compositing" type="bool" value="false"/><property name="workspace_count" type="int" value="1"/><property name="easy_click" type="string" value="Alt"/></property></channel>
D
cat >$X/xfce4-panel.xml <<'D'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0"><property name="configver" type="int" value="2"/>
<property name="panels" type="array"><value type="int" value="1"/><property name="dark-mode" type="bool" value="true"/><property name="panel-1" type="empty">
<property name="position" type="string" value="p=6;x=0;y=0"/><property name="length" type="uint" value="100"/><property name="position-locked" type="bool" value="true"/><property name="size" type="uint" value="28"/><property name="icon-size" type="uint" value="16"/>
<property name="plugin-ids" type="array"><value type="int" value="1"/><value type="int" value="2"/><value type="int" value="3"/><value type="int" value="4"/><value type="int" value="5"/></property></property></property>
<property name="plugins" type="empty"><property name="plugin-1" type="string" value="applicationsmenu"><property name="button-title" type="string" value="Menu"/></property>
<property name="plugin-2" type="string" value="tasklist"><property name="grouping" type="uint" value="0"/><property name="show-handle" type="bool" value="false"/><property name="flat-buttons" type="bool" value="true"/></property>
<property name="plugin-3" type="string" value="separator"><property name="expand" type="bool" value="true"/><property name="style" type="uint" value="0"/></property>
<property name="plugin-4" type="string" value="systray"/>
<property name="plugin-5" type="string" value="clock"><property name="digital-layout" type="uint" value="3"/><property name="digital-time-format" type="string" value="%a %d %b  %H:%M"/><property name="digital-time-font" type="string" value="Noto Sans 10"/></property></property></channel>
D
cat >$X/xfce4-desktop.xml <<'D'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-desktop" version="1.0"><property name="backdrop" type="empty"><property name="screen0" type="empty"><property name="monitorscreen" type="empty"><property name="workspace0" type="empty">
<property name="image-style" type="int" value="5"/><property name="last-image" type="string" value="/usr/share/backgrounds/xfce/xfce-teal.jpg"/></property></property></property></property>
<property name="desktop-icons" type="empty"><property name="file-icons" type="empty"><property name="show-filesystem" type="bool" value="false"/><property name="show-removable" type="bool" value="false"/></property></property></channel>
D
cat >$H/.config/xfce4/terminal/terminalrc <<'D'
[Configuration]
FontName=DejaVu Sans Mono 11
MiscMenubarDefault=FALSE
TitleMode=TERMINAL_TITLE_REPLACE
MiscShowUnsafePasteDialog=FALSE
ScrollingLines=5000
ColorForeground=#d6d8dc
ColorBackground=#1f2329
ColorPalette=#1f2329;#e06c75;#98c379;#e5c07b;#61afef;#c678dd;#56b6c2;#d6d8dc;#5c6370;#e06c75;#98c379;#e5c07b;#61afef;#c678dd;#56b6c2;#ffffff
D
mkdir -p $H/.config/xfce4; echo 'TerminalEmulator=xfce4-terminal' >$H/.config/xfce4/helpers.rc
printf 'XDG_DESKTOP_DIR="$HOME/Desktop"\nXDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\nXDG_PICTURES_DIR="$HOME/Pictures"\n' >$H/.config/user-dirs.dirs
printf '[Default Applications]\ntext/plain=org.xfce.mousepad.desktop\ntext/html=firefox-esr.desktop\nx-scheme-handler/https=firefox-esr.desktop\n' >$H/.config/mimeapps.list
# ---- Firefox
printf '[General]\nStartWithLastProfile=1\nVersion=2\n[Profile0]\nName=lin\nIsRelative=1\nPath=lin\nDefault=1\n' >$H/.mozilla/firefox/profiles.ini
cat >$H/.mozilla/firefox/$U/user.js <<'D'
user_pref("browser.startup.page", 1);
user_pref("network.manage-offline-status", false);
user_pref("browser.startup.homepage", "https://portal.alderwood.internal/");
user_pref("browser.toolbars.bookmarks.visibility", "always");
user_pref("browser.tabs.warnOnClose", false);
user_pref("browser.sessionstore.resume_from_crash", false);
user_pref("browser.startup.couldRestoreSession.count", 99);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.bookmarks.restore_default_bookmarks", false);
user_pref("browser.urlbar.suggest.searches", false);
user_pref("browser.urlbar.suggest.quicksuggest.sponsored", false);
user_pref("browser.urlbar.suggest.topsites", false);
user_pref("browser.search.suggest.enabled", false);
user_pref("general.smoothScroll", false);
user_pref("widget.gtk.overlay-scrollbars.enabled", false);
user_pref("mousewheel.min_line_scroll_amount", 22);
user_pref("browser.newtabpage.enabled", false);
user_pref("sidebar.revamp", false);
user_pref("browser.tabs.hoverPreview.enabled", false);
user_pref("browser.ml.chat.enabled", false);
user_pref("extensions.pocket.enabled", false);
user_pref("identity.fxaccounts.enabled", false);
user_pref("network.captive-portal-service.enabled", false);
user_pref("network.connectivity-service.enabled", false);
user_pref("privacy.trackingprotection.enabled", false);
user_pref("reader.parse-on-load.enabled", false);
user_pref("browser.translations.enable", false);
D
cat >/usr/local/bin/firefox-esr <<D
#!/bin/sh
unset LD_PRELOAD
exec /usr/bin/firefox-esr --profile "\$HOME/.mozilla/firefox/${DESK_USER:-lin}" "\$@"
D
printf '#!/bin/sh\nexec /usr/bin/thunderbird --profile "$HOME/.thunderbird/%s" "$@"\n' "${DESK_USER:-lin}" >/usr/local/bin/thunderbird
chmod 755 /usr/local/bin/firefox-esr /usr/local/bin/thunderbird
# ---- Thunderbird
printf '[General]\nStartWithLastProfile=1\nVersion=2\n[Profile0]\nName=lin\nIsRelative=1\nPath=lin\nDefault=1\n' >$H/.thunderbird/profiles.ini
cat >$H/.thunderbird/$U/user.js <<'D'
user_pref("mail.accountmanager.accounts", "account1,account2");
user_pref("mail.accountmanager.defaultaccount", "account1");
user_pref("mail.accountmanager.localfoldersserver", "server2");
user_pref("mail.account.account1.identities", "id1");
user_pref("mail.account.account1.server", "server1");
user_pref("mail.account.account2.server", "server2");
user_pref("mail.identity.id1.fullName", "Lin Chen");
user_pref("mail.identity.id1.useremail", "lin.chen@alderwood-lab.org");
user_pref("mail.identity.id1.smtpServer", "smtp1");
user_pref("mail.identity.id1.valid", true);
user_pref("mail.identity.id1.compose_html", false);
user_pref("mail.identity.id1.reply_on_top", 1);
user_pref("mail.identity.id1.auto_quote", true);
user_pref("mail.compose.warned_about_customize_from", true);
user_pref("mailnews.reply_header_type", 1);
user_pref("mail.identity.id1.fcc_folder", "imap://lin@mail.alderwood-lab.org/Sent");
user_pref("mail.identity.id1.draft_folder", "imap://lin@mail.alderwood-lab.org/Drafts");
user_pref("mail.server.server1.hostname", "mail.alderwood-lab.org");
user_pref("mail.server.server1.type", "imap");
user_pref("mail.server.server1.port", 143);
user_pref("mail.server.server1.socketType", 0);
user_pref("mail.server.server1.authMethod", 3);
user_pref("mail.server.server1.userName", "lin");
user_pref("mail.server.server1.name", "lin.chen@alderwood-lab.org");
user_pref("mail.server.server1.check_new_mail", true);
user_pref("mail.server.server1.login_at_startup", true);
user_pref("mail.server.server1.use_idle", true);
user_pref("mail.server.server2.hostname", "Local Folders");
user_pref("mail.server.server2.type", "none");
user_pref("mail.server.server2.userName", "nobody");
user_pref("mail.server.server2.name", "Local Folders");
user_pref("mail.smtpservers", "smtp1");
user_pref("mail.smtp.defaultserver", "smtp1");
user_pref("mail.smtpserver.smtp1.hostname", "mail.alderwood-lab.org");
user_pref("mail.smtpserver.smtp1.port", 25);
user_pref("mail.smtpserver.smtp1.authMethod", 1);
user_pref("mail.smtpserver.smtp1.try_ssl", 0);
user_pref("mail.shell.checkDefaultClient", false);
user_pref("offline.autoDetect", false);
user_pref("offline.startup_state", 2);
user_pref("network.manage-offline-status", false);
user_pref("network.offline-mirrors-connectivity", false);
user_pref("mail.spotlight.firstRunDone", true);
user_pref("mail.rights.version", 1);
user_pref("mailnews.start_page.enabled", false);
user_pref("mail.showCondensedAddresses", true);
user_pref("mail.threadpane.listview", 1);
user_pref("mail.pane_config.dynamic", 0);
user_pref("mail.biff.show_alert", false);
user_pref("mail.biff.play_sound", false);
user_pref("mail.uifontsize", 14);
user_pref("mailnews.default_view_flags", 0);
user_pref("mailnews.default_sort_type", 18);
user_pref("mailnews.default_sort_order", 2);
user_pref("mail.tabs.autoHide", true);
user_pref("mail.fixed_width_messages", false);
user_pref("datareporting.policy.dataSubmissionPolicyBypassNotification", true);
user_pref("app.donation.eoy.version.viewed", 999);
user_pref("mail.inappnotifications.enabled", false);
user_pref("calendar.item.promptDelete", false);
user_pref("general.smoothScroll", false);
user_pref("widget.gtk.overlay-scrollbars.enabled", false);
user_pref("mail.compose.autosave", false);
user_pref("mail.warn_on_send_accel_key", false);
user_pref("mail.spam.manualMark", false);
D
sed -i "s/^Name=lin$/Name=$U/; s/^Path=lin$/Path=$U/" $H/.mozilla/firefox/profiles.ini $H/.thunderbird/profiles.ini
sed -i "s/lin\.chen@alderwood-lab\.org/$MAIL/g; s/mail\.alderwood-lab\.org/mail.${MAIL#*@}/g; s/\"Lin Chen\"/\"$NAME\"/; s/\"lin\"/\"$U\"/; s#imap://lin@#imap://$U@#" $H/.thunderbird/$U/user.js
if [[ -n ${DESK_START_PAGE:-} ]]; then sed -i "s#https://portal\.alderwood\.internal/#$DESK_START_PAGE#" $H/.mozilla/firefox/$U/user.js; fi
# ---- LibreOffice: no first-run messages
mkdir -p $H/.config/libreoffice/4/user
cat >$H/.config/libreoffice/4/user/registrymodifications.xcu <<'D'
<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Setup/Product"><prop oor:name="ooSetupLastVersion" oor:op="fuse"><value>7.4</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="FirstRun" oor:op="fuse"><value>false</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Misc"><prop oor:name="ShowTipOfTheDay" oor:op="fuse"><value>false</value></prop></item>
<item oor:path="/org.openoffice.Office.Common/Save/Document"><prop oor:name="WarnAlienFormat" oor:op="fuse"><value>false</value></prop></item>
</oor:items>
D
chown -R $U:$U $H
