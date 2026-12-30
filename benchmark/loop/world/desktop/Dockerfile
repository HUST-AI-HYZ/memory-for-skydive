# The museum's desktop for one long run: no terminal, no games, nothing that starts a command.
ARG BASE=portable
FROM debian:bookworm-slim AS clock
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev
COPY simclock.c /simclock.c
RUN gcc -O2 -Wall -shared -fPIC -o /simclock.so /simclock.c -ldl -lpthread

FROM debian:bookworm-slim AS portable
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    xfce4 xfce4-notifyd x11-utils x11-xserver-utils xvfb dbus-x11 xdotool wmctrl desktop-file-utils libglib2.0-bin \
    firefox-esr thunderbird dovecot-imapd openssl libnss3-tools mousepad ristretto galculator \
    libreoffice-calc libreoffice-writer libreoffice-impress libreoffice-gtk3 locales \
    greybird-gtk-theme elementary-xfce-icon-theme papirus-icon-theme fonts-liberation2 fonts-noto-core \
    fonts-hack fonts-dejavu-core tesseract-ocr tesseract-ocr-eng python3 python3-xlib python3-numpy \
    python3-pil python3-odf python3-openpyxl python3-bs4 python3-lxml procps \
 && rm -rf /var/lib/apt/lists/* && sed -i 's/# en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && locale-gen \
 && useradd -m -u 1000 -s /bin/bash edda && update-desktop-database /usr/share/applications
COPY --from=clock /simclock.so /usr/local/lib/simclock.so
RUN printf '[org.xfce.mousepad.preferences.view]\nfont-name="DejaVu Sans Mono 14"\nuse-default-monospace-font=false\nword-wrap=true\n' >/usr/share/glib-2.0/schemas/90_desk.gschema.override && glib-compile-schemas /usr/share/glib-2.0/schemas

FROM ${BASE}
RUN rm -f /usr/bin/xfce4-terminal /usr/bin/xfrun4 /usr/bin/xfce4-appfinder /usr/bin/htop /usr/bin/vim* /usr/bin/vi /usr/bin/view /usr/bin/ex /usr/bin/x11vnc /usr/bin/exo-desktop-item-edit /usr/games/* /usr/bin/x-terminal-emulator /usr/bin/xfce4-taskmanager /usr/bin/gnumeric* \
 && cd /usr/share/applications && mkdir /tmp/keep && mv firefox-esr.desktop thunderbird.desktop thunar.desktop org.xfce.mousepad.desktop org.xfce.ristretto.desktop galculator.desktop libreoffice-calc.desktop libreoffice-writer.desktop libreoffice-impress.desktop mimeinfo.cache /tmp/keep/ \
 && rm -f *.desktop && mv /tmp/keep/* . && rmdir /tmp/keep && update-desktop-database /usr/share/applications 2>/dev/null; rm -rf /recorder /release /out; \
 find /etc /usr/local /opt /home /srv /mnt /media /usr/share/applications -xdev -newermt 2026-12-05 -exec touch -h -d "2026-12-04 07:12" {} + ; true
