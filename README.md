# ubuntu-desk

A complete Ubuntu 24.04 desktop image for container platforms (built for CranL).

## What is inside

| Port | Service |
|---|---|
| 6901 | nginx — the only public entrypoint |
| 6902 | noVNC / websockify → VNC 5901 |
| 5901 | TigerVNC + XFCE desktop |
| 9130 | Service Manager (internal) |
| 9131 | System dashboard (internal) |

- **XFCE desktop** over noVNC (password `headless`).
- **supervisord** supervises every process.
- **Service Manager** at `/manager/` and on the desktop: add `name + local port`
  and get a public link `https://<app>/svc/<name>/` (nginx reload is automatic).
- **System dashboard** at `/sysinfo/` and on the desktop: real cgroup v2 limits
  (2 vCPU / 2 GB RAM / actual swap) plus live usage, disk and top processes.
- **persistctl** to persist any directory across image updates.
- **headless** user with passwordless sudo.

## Persistence

Attach volumes (CranL) to:

```
/home /var /opt /usr/local /root /srv
```

`/etc`, `/usr`, `/bin`, `/lib`, `/boot` are reserved by the platform and cannot
be volumes. Use:

```bash
persistctl add /etc/some/config     # move it to /home/headless/.persist and symlink
persistctl etc-save                 # full /etc backup into the volume
persistctl etc-restore <tar.gz>
persistctl apt-save                 # remember apt packages
persistctl apt-restore              # reinstall them after an image update
```

`/etc/nginx/services` and user supervisord programs are already symlinked into
`/home/headless/.persist` by the entrypoint, so links and services survive.

## Live deployment

```
https://my-deskitop-8576fd78-pdxtjy.cranl.net
```

| What | Where |
|---|---|
| Desktop (noVNC) | `/` → `/vnc.html` — VNC password `headless` |
| Service Manager | `/manager/` |
| System dashboard | `/sysinfo/` |
| SSH/terminal user | `headless` / `headless`, passwordless sudo |

### Verified persistence

- 1 full image redeploy (pull of a new image) + 3 container restarts.
- Files in `/home`, `/var`, `/opt`, `/usr/local`, `/root`, `/srv` and
  `/var/log` survived every time.
- nginx service links (in `/etc/nginx/services` → volume) survived too.
- Limits reported by `/sysinfo/api/stats`: **2 vCPU**, **2 GB RAM**,
  **2 GB swap** (all read from cgroup v2).

## Persistent background service

Supervisord reads the image config plus everything in
`/home/headless/.persist/supervisor/*.conf`:

```bash
cat > /home/headless/.persist/supervisor/myapp.conf <<'EOF'
[program:myapp]
command=/usr/bin/python3 -m http.server 9001 --directory /home/headless
user=headless
autostart=true
autorestart=true
stdout_logfile=/var/log/supervisor/myapp.log
stderr_logfile=/var/log/supervisor/myapp.err.log
EOF
sudo supervisorctl reread && sudo supervisorctl update
```

Then, in `/manager/`, add `myapp` → port `9001`; the public link becomes
`https://<app>/svc/myapp/`. Both the program config and the link survive
image updates.

## Build

GitHub Actions builds and pushes:

```
ghcr.io/<owner>/ubuntu-desk:latest
```

## Run locally

```bash
docker run -d -p 6901:6901 \
  -v desk-home:/home \
  ghcr.io/<owner>/ubuntu-desk:latest
# open http://localhost:6901/  (VNC password: headless)
```

The package is private by default; make it public in GitHub → Packages, or pass
registry credentials when deploying.
