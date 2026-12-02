#!/usr/bin/env python3
"""Tiny desktop window (GTK + WebKit) for the manager / system pages."""
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")

from gi.repository import Gtk, WebKit2  # noqa: E402

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:6901/manager/"
TITLE = sys.argv[2] if len(sys.argv) > 2 else "Desktop Manager"

# Prefer the app's public HTTPS address (written by the entrypoint from PUBLIC_URL).
try:
    with open("/home/headless/.persist/public_url", "r", encoding="utf-8") as fh:
        public_base = fh.read().strip().rstrip("/")
except Exception:
    public_base = ""

if public_base and "127.0.0.1" in URL:
    URL = public_base + URL.split("127.0.0.1:6901", 1)[-1]

win = Gtk.Window(title=TITLE)
win.set_default_size(1200, 800)
view = WebKit2.WebView()
view.load_uri(URL)
win.add(view)
win.connect("destroy", Gtk.main_quit)
win.show_all()
Gtk.main()
