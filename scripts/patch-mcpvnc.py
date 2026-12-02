#!/usr/bin/env python3
"""Compatibility patch for @hrrrsn/mcp-vnc 1.0.2.

The first framebuffer of @computernewb/nodejs-rfb is emitted as
`firstFrameUpdate`; mcp-vnc waits for `frameUpdated`, so every connection
times out. Wait for the first frame instead (screenshots still use
`frameUpdated` for their incremental refresh).
"""
PATH = "/usr/lib/node22/lib/node_modules/@hrrrsn/mcp-vnc/dist/vnc/client.js"

with open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()

if "vncClient.on('firstFrameUpdate'" in src:
    print("mcp-vnc patch already applied")
else:
    src = src.replace("vncClient.on('frameUpdated'", "vncClient.on('firstFrameUpdate'", 1)
    with open(PATH, "w", encoding="utf-8") as fh:
        fh.write(src)
    print("mcp-vnc patched: firstFrameUpdate")
