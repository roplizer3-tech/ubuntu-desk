#!/bin/bash
# Container entrypoint: prepare the persistent layout, then run supervisord.
set -e

PERSIST=/home/headless/.persist

# ---------- persistent layout -------------------------------------------
mkdir -p "$PERSIST"/nginx/services "$PERSIST"/supervisor "$PERSIST"/paths \
         "$PERSIST"/backups "$PERSIST"/apt "$PERSIST"/etc

# nginx per-service configs live in the volume
mkdir -p /etc/nginx/services
if [ ! -L /etc/nginx/services ]; then
    rm -rf /etc/nginx/services
    ln -sfn "$PERSIST/nginx/services" /etc/nginx/services
fi

# VNC password + runtime dir
mkdir -p /home/headless/.vnc /tmp/runtime-headless
if [ ! -s /home/headless/.vnc/passwd ]; then
    x11vnc -storepasswd headless /home/headless/.vnc/passwd
    chmod 600 /home/headless/.vnc/passwd
fi
chown -R headless:headless "$PERSIST" /home/headless/.vnc /tmp/runtime-headless
chmod 700 /tmp/runtime-headless

# keep /home/headless owned by headless even when the volume came from another image
if [ "$(stat -c %u /home/headless)" != "1001" ]; then
    chown -R 1001:1001 /home/headless
fi

# re-create symlinks for directories the user asked to persist
/usr/bin/persistctl boot || true

# desktop shortcuts (the volume's Desktop directory shadows the image one)
mkdir -p /home/headless/Desktop
ln -sfn /usr/share/applications/service-manager.desktop "/home/headless/Desktop/Service Manager.desktop"
ln -sfn /usr/share/applications/system-monitor.desktop "/home/headless/Desktop/System Monitor.desktop"
chown -h 1001:1001 "/home/headless/Desktop/Service Manager.desktop" "/home/headless/Desktop/System Monitor.desktop"

# the app's public HTTPS address (set per app in CranL), used by the desktop apps
if [ -n "${PUBLIC_URL:-}" ]; then
    printf '%s\n' "${PUBLIC_URL%/}" > "$PERSIST/public_url"
    chown 1001:1001 "$PERSIST/public_url"
fi

# nginx + supervisor runtime dirs (the /var volume may be fresh)
mkdir -p /var/log/nginx /var/log/supervisor /run \
         /var/lib/nginx/body /var/lib/nginx/proxy /var/lib/nginx/fastcgi \
         /var/lib/nginx/uwsgi /var/lib/nginx/scgi
chown -R www-data:www-data /var/lib/nginx 2>/dev/null || true
rm -f /run/nginx.pid /run/supervisor.sock

# ---------- run ----------------------------------------------------------
exec /usr/bin/supervisord -c /etc/supervisor/supervisord.conf -n
