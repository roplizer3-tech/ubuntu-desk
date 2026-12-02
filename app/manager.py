#!/usr/bin/env python3
"""Service Manager: expose local ports as /svc/<name>/ links through nginx."""
import json
import os
import re
import subprocess

from flask import Flask, jsonify, redirect, request

PERSIST = "/home/headless/.persist"
REGISTRY = os.path.join(PERSIST, "services.json")
CONF_DIR = "/etc/nginx/services"
PUBLIC_BASE = os.environ.get("PUBLIC_URL", "").rstrip("/")

app = Flask(__name__)


def load_services():
    try:
        with open(REGISTRY, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_services(data):
    os.makedirs(PERSIST, exist_ok=True)
    tmp = REGISTRY + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    os.replace(tmp, REGISTRY)


def reload_nginx():
    for cmd in (["sudo", "-n", "nginx", "-t"], ["sudo", "-n", "nginx", "-s", "reload"]):
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=15)
        except Exception as exc:
            return str(exc)
    return None


def listening_ports():
    ports = set()
    try:
        out = subprocess.check_output(["ss", "-ltn"], text=True, timeout=10)
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 4:
                addr = parts[3]
                if ":" in addr:
                    try:
                        ports.add(int(addr.rsplit(":", 1)[1]))
                    except ValueError:
                        pass
    except Exception:
        pass
    return sorted(ports)


def conf_for(name, port):
    return f"""location /svc/{name}/ {{
    proxy_pass http://127.0.0.1:{port}/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Prefix /svc/{name};
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $connection_upgrade;
    proxy_read_timeout 3600s;
    proxy_buffering off;
}}
"""


PAGE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Service Manager</title>
<style>
  :root { color-scheme: light; --bg:#f6f8fa; --card:#fff; --ink:#1f2328; --muted:#6b7280; --green:#196d31; --line:#e5e7eb; }
  * { box-sizing: border-box; }
  body { margin:0; font-family: system-ui, "Segoe UI", Tahoma, sans-serif; background:var(--bg); color:var(--ink); }
  header { background:var(--green); color:#fff; padding:18px 24px; font-size:20px; font-weight:700; }
  main { max-width:900px; margin:24px auto; padding:0 16px; display:grid; gap:18px; }
  .card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; }
  h2 { margin:0 0 12px; font-size:16px; }
  label { display:block; font-size:13px; color:var(--muted); margin:8px 0 4px; }
  input { width:100%; padding:10px 12px; border:1px solid var(--line); border-radius:8px; font-size:14px; }
  button { margin-top:12px; background:var(--green); color:#fff; border:0; border-radius:8px; padding:10px 16px; font-size:14px; cursor:pointer; }
  button.danger { background:#b91c1c; margin:0; padding:6px 10px; font-size:12px; }
  table { width:100%; border-collapse:collapse; font-size:14px; }
  th, td { text-align:right; padding:10px 8px; border-bottom:1px solid var(--line); }
  code { background:#eef2f5; padding:2px 6px; border-radius:6px; direction:ltr; display:inline-block; }
  .muted { color:var(--muted); font-size:12px; }
  .row { display:grid; grid-template-columns:1fr 160px; gap:12px; }
</style>
</head>
<body>
<header>Service Manager — روابط الخدمات</header>
<main>
  <section class="card">
    <h2>إضافة خدمة</h2>
    <div class="row">
      <div><label>الاسم (a-z 0-9 -)</label><input id="name" placeholder="my-app"></div>
      <div><label>البورت المحلي</label><input id="port" type="number" min="1" max="65535" placeholder="3000"></div>
    </div>
    <button onclick="add()">إضافة الرابط</button>
    <p class="muted" id="msg"></p>
  </section>
  <section class="card">
    <h2>الخدمات</h2>
    <table>
      <thead><tr><th>الاسم</th><th>البورت</th><th>الرابط</th><th></th></tr></thead>
      <tbody id="rows"><tr><td colspan="4" class="muted">لا توجد خدمات بعد</td></tr></tbody>
    </table>
  </section>
  <section class="card">
    <h2>البورتات المفتوحة الآن</h2>
    <p id="ports" class="muted">…</p>
  </section>
</main>
<script>
const PUBLIC_BASE = "__PUBLIC_BASE__";
const base = PUBLIC_BASE || location.origin;
async function refresh() {
  const r = await fetch('api/services');
  const data = await r.json();
  const rows = document.getElementById('rows');
  const names = Object.keys(data);
  if (!names.length) {
    rows.innerHTML = '<tr><td colspan="4" class="muted">لا توجد خدمات بعد</td></tr>';
  } else {
    rows.innerHTML = names.map(n => {
      const url = base + '/svc/' + n + '/';
      return `<tr><td>${n}</td><td>${data[n].port}</td>
        <td><a href="${url}" target="_blank"><code>${url}</code></a></td>
        <td><button class="danger" onclick="del('${n}')">حذف</button></td></tr>`;
    }).join('');
  }
  const p = await fetch('api/ports');
  document.getElementById('ports').textContent = (await p.json()).ports.join(', ') || 'لا يوجد';
}
async function add() {
  const name = document.getElementById('name').value.trim();
  const port = Number(document.getElementById('port').value);
  const r = await fetch('api/services', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({name, port})
  });
  const j = await r.json();
  document.getElementById('msg').textContent = r.ok ? ('تم: ' + base + j.url) : ('خطأ: ' + (j.error || r.status));
  if (r.ok) { document.getElementById('name').value=''; document.getElementById('port').value=''; refresh(); }
}
async function del(n) {
  if (!confirm('حذف ' + n + '؟')) return;
  await fetch('api/services/' + n, {method: 'DELETE'});
  refresh();
}
refresh();
</script>
</body>
</html>
"""


@app.get("/manager")
def index_redirect():
    return redirect("/manager/")


@app.get("/manager/")
def index():
    return PAGE.replace("__PUBLIC_BASE__", PUBLIC_BASE)


@app.get("/manager/api/services")
def api_services():
    return jsonify(load_services())


@app.post("/manager/api/services")
def api_add():
    data = request.get_json(silent=True) or request.form
    name = re.sub(r"[^a-z0-9-]", "-", str(data.get("name", "")).lower()).strip("-")
    try:
        port = int(data.get("port", 0))
    except (TypeError, ValueError):
        port = 0
    if not name or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,30}", name):
        return jsonify({"error": "اسم غير صالح"}), 400
    if not (1 <= port <= 65535):
        return jsonify({"error": "بورت غير صالح"}), 400

    os.makedirs(CONF_DIR, exist_ok=True)
    with open(os.path.join(CONF_DIR, name + ".conf"), "w", encoding="utf-8") as fh:
        fh.write(conf_for(name, port))

    services = load_services()
    services[name] = {"name": name, "port": port}
    save_services(services)

    err = reload_nginx()
    if err:
        return jsonify({"error": "nginx: " + err}), 500
    return jsonify({"ok": True, "url": f"/svc/{name}/"})


@app.delete("/manager/api/services/<name>")
def api_delete(name):
    services = load_services()
    services.pop(name, None)
    save_services(services)
    conf = os.path.join(CONF_DIR, name + ".conf")
    if os.path.exists(conf):
        os.remove(conf)
    err = reload_nginx()
    if err:
        return jsonify({"error": "nginx: " + err}), 500
    return jsonify({"ok": True})


@app.get("/manager/api/ports")
def api_ports():
    return jsonify({"ports": listening_ports()})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=9130, threaded=True)
