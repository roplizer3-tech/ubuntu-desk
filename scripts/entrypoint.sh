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
    printf 'headless\n' | vncpasswd -f > /home/headless/.vnc/passwd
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

# nginx runtime dirs
mkdir -p /var/log/nginx /run
rm -f /run/nginx.pid /run/supervisor.sock

# ---------- run ----------------------------------------------------------
exec /usr/bin/supervisord -c /etc/supervisor/supervisord.conf -n
