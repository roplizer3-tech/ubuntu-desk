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
