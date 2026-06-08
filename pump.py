# pump.py — pump control with ALL safety limits enforced here.
#
# Every path to the pump (the auto loop AND the web "Refill Now" button) goes
# through Pump.request_refill(), so the safety limits can't be bypassed.

import time
from machine import Pin

import config


# Result codes returned by request_refill().
REFILL_DONE = "done"
REFILL_NOT_LOW = "not_low"            # reservoir wasn't actually low
REFILL_COOLDOWN = "cooldown"          # MIN_SECONDS_BETWEEN_REFILLS not elapsed
REFILL_DAILY_CAP = "daily_cap"        # MAX_PUMP_RUNS_PER_DAY reached
REFILL_BUCKET_EMPTY = "bucket_empty"  # external bucket empty — protect the pump
REFILL_SENSOR_ERROR = "sensor_error"  # could not trust a reading -> did not pump
REFILL_PAUSED = "paused"              # auto-watering paused (manual override only)

_DAY_SECONDS = 86400


def _now():
    return int(time.time())


class Pump:
    def __init__(self, event_log):
        self._log = event_log
        # Drive the relay to its OFF state BEFORE anything else so a floating
        # pin during boot can't leave the pump running.
        self._relay = Pin(config.PIN_RELAY, Pin.OUT)
        self._off_value = 1 if not config.RELAY_ACTIVE_HIGH else 0
        self._on_value = 0 if not config.RELAY_ACTIVE_HIGH else 1
        self._relay.value(self._off_value)

        self.running = False
        self.last_refill_time = None
        # Seed the daily counter from persisted history so the cap survives a
        # reboot. _refill_times holds epoch seconds of past refills.
        self._refill_times = list(self._log.timestamps("refill"))

    # --- relay primitives --------------------------------------------------

    def _relay_on(self):
        self._relay.value(self._on_value)
        self.running = True

    def _relay_off(self):
        self._relay.value(self._off_value)
        self.running = False

    # --- safety accounting -------------------------------------------------

    def _refills_last_24h(self):
        now = _now()
        count = 0
        for t in self._refill_times:
            dt = now - t
            if dt < 0:
                dt = 0            # clock reset across reboot — count it (safe)
            if dt < _DAY_SECONDS:
                count += 1
        return count

    def _cooldown_remaining(self):
        if self.last_refill_time is None:
            return 0
        elapsed = _now() - self.last_refill_time
        if elapsed < 0:
            # Clock went backwards (reboot). Forget the stale cooldown.
            self.last_refill_time = None
            return 0
        remaining = config.MIN_SECONDS_BETWEEN_REFILLS - elapsed
        return remaining if remaining > 0 else 0

    # --- the only way to run the pump -------------------------------------

    def request_refill(self, reservoir_float, bucket_float=None, manual=False):
        """Refill the internal reservoir if (and only if) it is safe to do so.

        Returns one of the REFILL_* codes. `manual` requests still obey every
        safety limit; they only bypass the auto-pause flag (handled by caller).
        """
        # 1. Trust the reservoir reading, debounced. Any error -> do not pump.
        try:
            low = not reservoir_float.stable_water_present(
                config.FLOAT_DEBOUNCE_SECONDS
            )
        except Exception:
            self._log.record("error", what="reservoir_float")
            return REFILL_SENSOR_ERROR

        if not low:
            return REFILL_NOT_LOW

        # 2. Never dry-run the pump if the external bucket is empty.
        if bucket_float is not None:
            try:
                if not bucket_float.water_present():
                    return REFILL_BUCKET_EMPTY
            except Exception:
                self._log.record("error", what="bucket_float")
                return REFILL_SENSOR_ERROR

        # 3. Cooldown + daily cap.
        if self._cooldown_remaining() > 0:
            return REFILL_COOLDOWN
        if self._refills_last_24h() >= config.MAX_PUMP_RUNS_PER_DAY:
            return REFILL_DAILY_CAP

        # 4. Safe to dose. Run for a fixed time, hard-capped, relay always off
        #    afterwards even if something raises mid-run.
        ran = self._run_dose()

        ts = _now()
        self.last_refill_time = ts
        self._refill_times.append(ts)
        self._log.record("refill", seconds=round(ran, 1), manual=manual)
        return REFILL_DONE

    def _run_dose(self):
        dose = min(config.PUMP_RUN_SECONDS, config.MAX_CONTINUOUS_PUMP_SECONDS)
        start = time.ticks_ms()
        ceiling_ms = config.MAX_CONTINUOUS_PUMP_SECONDS * 1000
        self._relay_on()
        try:
            while True:
                elapsed_ms = time.ticks_diff(time.ticks_ms(), start)
                if elapsed_ms >= dose * 1000:
                    break
                if elapsed_ms >= ceiling_ms:    # belt-and-suspenders
                    break
                time.sleep_ms(100)
        finally:
            self._relay_off()                   # NEVER leave the pump on
        return time.ticks_diff(time.ticks_ms(), start) / 1000

    # --- status helpers for the dashboard ---------------------------------

    def refills_today(self):
        return self._refills_last_24h()

    def emergency_stop(self):
        self._relay_off()
