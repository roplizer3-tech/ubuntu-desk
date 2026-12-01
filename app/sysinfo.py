#!/usr/bin/env python3
"""System dashboard: real cgroup v2 limits (2 vCPU / 2 GB / actual swap)."""
import os
import shutil
import subprocess
import time

from flask import Flask, jsonify, redirect

app = Flask(__name__)

CG = "/sys/fs/cgroup"
_last = {"usage": None, "t": None}


def read(path, default=""):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except Exception:
        return default


def cpu_info():
    quota, period = None, 100000
    parts = read(f"{CG}/cpu.max").split()
    if len(parts) == 2:
        if parts[0] != "max":
            try:
                quota = int(parts[0])
                period = int(parts[1])
            except ValueError:
                pass
    usage = 0
    for line in read(f"{CG}/cpu.stat").splitlines():
        if line.startswith("usage_usec "):
            try:
                usage = int(line.split()[1])
            except ValueError:
                pass
    now = time.time()
    percent = None
    if _last["usage"] is not None and now > _last["t"]:
        delta = max(0, usage - _last["usage"])
        cores = (quota / period) if quota else (os.cpu_count() or 1)
        percent = round(delta / 1e6 / (now - _last["t"]) / max(cores, 1) * 100, 1)
    _last["usage"], _last["t"] = usage, now
    return {"quota_cores": round(quota / period, 2) if quota else None, "usage_usec": usage, "percent": percent}


def mem_info():
    def num(name):
        v = read(f"{CG}/{name}")
        return None if v in ("", "max") else int(v)

    cur, mx = num("memory.current"), num("memory.max")
    swap_cur, swap_max = num("memory.swap.current"), num("memory.swap.max")
    return {
        "current": cur,
        "max": mx,
        "percent": round(cur / mx * 100, 1) if cur and mx else None,
        "swap_current": swap_cur,
        "swap_max": swap_max,
        "swap_percent": round(swap_cur / swap_max * 100, 1) if swap_cur and swap_max else None,
    }


def top_procs():
    try:
        out = subprocess.check_output(
            ["ps", "-eo", "pid,comm,%cpu,%mem,rss", "--sort=-%mem"],
            text=True, timeout=10,
        )
        lines = out.splitlines()[1:11]
        procs = []
        for line in lines:
            parts = line.split(None, 4)
            if len(parts) == 5:
                procs.append({"pid": parts[0], "name": parts[1], "cpu": parts[2], "mem": parts[3], "rss_kb": parts[4]})
        return procs
    except Exception:
        return []


def stats():
    load = read("/proc/loadavg").split()[:3]
    disk = shutil.disk_usage("/")
    return {
        "cpu": cpu_info(),
        "memory": mem_info(),
        "load": load,
        "disk": {"total": disk.total, "used": disk.used, "free": disk.free, "percent": round(disk.used / disk.total * 100, 1)},
        "uptime": float(read("/proc/uptime").split()[0] or 0),
        "hostname": read("/etc/hostname", "container"),
        "procs": top_procs(),
    }


PAGE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>System</title>
<style>
  :root { color-scheme: light; --bg:#f6f8fa; --card:#fff; --ink:#1f2328; --muted:#6b7280; --green:#196d31; --line:#e5e7eb; }
  * { box-sizing:border-box; }
  body { margin:0; font-family: system-ui, "Segoe UI", Tahoma, sans-serif; background:var(--bg); color:var(--ink); }
  header { background:var(--green); color:#fff; padding:18px 24px; font-size:20px; font-weight:700; }
  main { max-width:1000px; margin:24px auto; padding:0 16px; display:grid; gap:18px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:18px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; }
  h2 { margin:0 0 10px; font-size:15px; }
  .big { font-size:26px; font-weight:700; }
  .muted { color:var(--muted); font-size:13px; }
  .bar { height:10px; background:#e8ecef; border-radius:6px; overflow:hidden; margin-top:10px; }
  .bar > i { display:block; height:100%; background:var(--green); width:0%; transition:width .4s; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th,td { text-align:right; padding:8px 6px; border-bottom:1px solid var(--line); }
  code { direction:ltr; }
</style>
</head>
<body>
<header>لوحة النظام — الحدود الحقيقية للحاوية</header>
<main>
  <section class="grid">
    <div class="card"><h2>المعالج</h2><div class="big" id="cpu">…</div><div class="muted" id="cpul"></div><div class="bar"><i id="cpub"></i></div></div>
    <div class="card"><h2>الذاكرة</h2><div class="big" id="mem">…</div><div class="muted" id="meml"></div><div class="bar"><i id="memb"></i></div></div>
    <div class="card"><h2>Swap</h2><div class="big" id="swap">…</div><div class="muted" id="swapl"></div><div class="bar"><i id="swapb"></i></div></div>
    <div class="card"><h2>القرص</h2><div class="big" id="disk">…</div><div class="muted" id="diskl"></div><div class="bar"><i id="diskb"></i></div></div>
  </section>
  <section class="card"><h2>الحمل / Uptime</h2><p class="muted" id="load">…</p></section>
  <section class="card"><h2>أعلى العمليات استهلاكًا</h2><table><thead><tr><th>PID</th><th>الاسم</th><th>CPU%</th><th>MEM%</th><th>RSS</th></tr></thead><tbody id="procs"></tbody></table></section>
</main>
<script>
const gb = n => (n/1073741824).toFixed(2)+' GB';
const mb = n => (n/1048576).toFixed(0)+' MB';
async function tick(){
  const s = await (await fetch('api/stats')).json();
  const c = s.cpu, m = s.memory, d = s.disk;
  document.getElementById('cpu').textContent = (c.percent ?? '—') + '%';
  document.getElementById('cpul').textContent = 'حد ' + (c.quota_cores ?? '?') + ' vCPU';
  document.getElementById('cpub').style.width = Math.min(c.percent || 0, 100) + '%';
  document.getElementById('mem').textContent = mb(m.current);
  document.getElementById('meml').textContent = 'من ' + (m.max ? mb(m.max) : '—');
  document.getElementById('memb').style.width = Math.min(m.percent || 0, 100) + '%';
  document.getElementById('swap').textContent = m.swap_max ? mb(m.swap_current) : 'غير متاح';
  document.getElementById('swapl').textContent = m.swap_max ? 'من ' + mb(m.swap_max) : 'المنصة لا توفر Swap';
  document.getElementById('swapb').style.width = Math.min(m.swap_percent || 0, 100) + '%';
  document.getElementById('disk').textContent = gb(d.used);
  document.getElementById('diskl').textContent = 'من ' + gb(d.total) + ' (' + d.percent + '%)';
  document.getElementById('diskb').style.width = d.percent + '%';
  document.getElementById('load').textContent = 'load: ' + s.load.join('  ') + '   |   uptime: ' + (s.uptime/3600).toFixed(1) + ' h   |   ' + s.hostname;
  document.getElementById('procs').innerHTML = s.procs.map(p =>
    `<tr><td><code>${p.pid}</code></td><td>${p.name}</td><td>${p.cpu}</td><td>${p.mem}</td><td>${p.rss_kb} KB</td></tr>`).join('');
}
tick(); setInterval(tick, 2000);
</script>
</body>
</html>
"""


@app.get("/sysinfo")
def index_redirect():
    return redirect("/sysinfo/")


@app.get("/sysinfo/")
def index():
    return PAGE


@app.get("/sysinfo/api/stats")
def api_stats():
    return jsonify(stats())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=9131, threaded=True)
