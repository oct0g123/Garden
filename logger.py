# logger.py — event history kept in memory and mirrored to flash.
#
# Refill events are rare, so appending one JSON line per event costs negligible
# flash wear and lets the daily-refill safety cap survive reboots/power blips.

import time

try:
    import ujson as json
except ImportError:
    import json

import config


class EventLog:
    def __init__(self, path=None, max_memory=None):
        self._path = path or config.EVENT_LOG_FILE
        self._max = max_memory or config.EVENT_HISTORY_MAX
        self._events = []          # most-recent-last, capped at self._max
        self._load()

    def _load(self):
        try:
            with open(self._path, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        self._events.append(json.loads(line))
                    except (ValueError, OSError):
                        continue      # skip a corrupt/partial line
        except OSError:
            pass                       # no log yet — first boot
        if len(self._events) > self._max:
            self._events = self._events[-self._max:]

    def record(self, kind, **data):
        event = {"t": int(time.time()), "kind": kind}
        event.update(data)
        self._events.append(event)
        if len(self._events) > self._max:
            self._events = self._events[-self._max:]
        try:
            with open(self._path, "a") as f:
                f.write(json.dumps(event) + "\n")
        except OSError:
            pass                       # flash full / read-only — keep running
        return event

    def recent(self):
        return list(self._events)

    def timestamps(self, kind):
        return [e["t"] for e in self._events if e.get("kind") == kind]
