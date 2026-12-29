# The recorder: looks at the display of the desktop from a container of its own.
FROM python:3.11-slim-bookworm
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libxcb1 libxcb-randr0 libxcb-render0 libxcb-shm0 libxcb-xfixes0 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir Pillow==13.0.0 mss==10.2.0 numpy==2.4.6 python-xlib==0.33
