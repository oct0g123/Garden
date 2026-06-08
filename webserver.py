# webserver.py — WiFi dashboard (Phase 2). NOT YET IMPLEMENTED.
#
# Planned for Phase 2 (introduces uasyncio so the refill loop and the HTTP
# server share the event loop without blocking each other):
#
#   GET  /         -> single self-contained, mobile-friendly dashboard page
#   GET  /status   -> JSON of all current readings + state (10s auto-refresh)
#   POST /refill   -> manual refill via Pump.request_refill(manual=True)
#   POST /pause    -> set auto-refill paused
#   POST /resume   -> clear auto-refill paused
#
# Will reuse the SAME pump.Pump instance so every refill path stays behind the
# safety limits. Likely built on microdot (asyncio-native, single file, no CDN
# dependency so it works on a LAN without internet).

raise NotImplementedError("webserver is a Phase 2 feature — not built yet")
