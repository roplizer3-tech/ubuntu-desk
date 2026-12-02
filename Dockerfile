FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV TZ=UTC

RUN apt-get update && apt-get install -y --no-install-recommends \
    xfce4 xfce4-terminal dbus-x11 x11-xserver-utils \
    tigervnc-standalone-server tigervnc-common \
    novnc websockify \
    nginx supervisor \
    python3 python3-flask \
    python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 \
    sudo curl wget git nano htop procps iproute2 net-tools lsof \
    ca-certificates tzdata locales openssl x11vnc xz-utils proot \
    && rm -rf /var/lib/apt/lists/*

# Node 22 + MCP servers: full shell (DesktopCommander) and VNC desktop control (mcp-vnc)
COPY scripts/patch-mcpvnc.py /tmp/patch-mcpvnc.py
RUN curl -fsSL https://nodejs.org/dist/v22.14.0/node-v22.14.0-linux-x64.tar.xz -o /tmp/node.tar.xz \
    && mkdir -p /usr/lib/node22 \
    && tar -xJf /tmp/node.tar.xz -C /usr/lib/node22 --strip-components=1 \
    && ln -sf /usr/lib/node22/bin/node /usr/bin/node \
    && ln -sf /usr/lib/node22/bin/npm /usr/bin/npm \
    && ln -sf /usr/lib/node22/bin/npx /usr/bin/npx \
    && /usr/lib/node22/bin/npm install -g --no-audit --no-fund \
       @hrrrsn/mcp-vnc@1.0.2 @wonderwhy-er/desktop-commander@0.3.4 supergateway@4.4.0 \
    && python3 /tmp/patch-mcpvnc.py \
    && rm -rf /tmp/node.tar.xz /root/.npm

# headless user: uid/gid 1001 matches the existing CranL volume ownership
RUN groupadd -g 1001 headless \
    && useradd -m -s /bin/bash -u 1001 -g 1001 headless \
    && echo 'headless:headless' | chpasswd \
    && echo 'headless ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/90-headless \
    && chmod 440 /etc/sudoers.d/90-headless \
    && mkdir -p /home/headless/.vnc /home/headless/Desktop \
    && x11vnc -storepasswd headless /home/headless/.vnc/passwd \
    && chmod 600 /home/headless/.vnc/passwd \
    && chown -R headless:headless /home/headless

# configs
COPY nginx/nginx.conf /etc/nginx/nginx.conf
COPY supervisor/supervisord.conf /etc/supervisor/supervisord.conf
COPY supervisor/conf.d/desktop.conf /etc/supervisor/conf.d/desktop.conf

# apps live in /usr/bin (image layer, updated with the image)
COPY scripts/entrypoint.sh /usr/bin/entrypoint.sh
COPY scripts/persistctl /usr/bin/persistctl
COPY app/manager.py /usr/bin/manager.py
COPY app/sysinfo.py /usr/bin/sysinfo.py
COPY app/manager_app.py /usr/bin/manager_app.py

# desktop entries
COPY desktop/service-manager.desktop /usr/share/applications/service-manager.desktop
COPY desktop/system-monitor.desktop /usr/share/applications/system-monitor.desktop

RUN chmod +x /usr/bin/entrypoint.sh /usr/bin/persistctl \
    /usr/share/applications/service-manager.desktop /usr/share/applications/system-monitor.desktop \
    && printf 'admin:%s\n' "$(openssl passwd -apr1 'Desk-1928!')" > /etc/nginx/.htpasswd \
    && chmod 640 /etc/nginx/.htpasswd && chown root:www-data /etc/nginx/.htpasswd \
    && mkdir -p /etc/nginx/services /var/log/supervisor /var/log/nginx /home/headless/Desktop \
    && mkdir -p /var/lib/nginx/body /var/lib/nginx/proxy /var/lib/nginx/fastcgi \
               /var/lib/nginx/uwsgi /var/lib/nginx/scgi \
    && ln -sfn /usr/share/applications/service-manager.desktop "/home/headless/Desktop/Service Manager.desktop" \
    && ln -sfn /usr/share/applications/system-monitor.desktop "/home/headless/Desktop/System Monitor.desktop" \
    && chown -h headless:headless "/home/headless/Desktop/Service Manager.desktop" "/home/headless/Desktop/System Monitor.desktop" \
    && chown -R headless:headless /home/headless/Desktop

EXPOSE 6901

CMD ["/usr/bin/entrypoint.sh"]
