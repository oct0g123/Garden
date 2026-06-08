# sensors.py — reading the float switches and the soil-moisture sensor.
#
# Fail-safe rule: if a reading cannot be trusted we raise SensorError. Callers
# must treat that as "do NOT pump" rather than risk flooding.

import time
from machine import Pin, ADC

import config


class SensorError(Exception):
    """Raised when a reading is unavailable or implausible."""


def _pull(name):
    if name == "up":
        return Pin.PULL_UP
    if name == "down":
        return Pin.PULL_DOWN
    return None


class FloatSwitch:
    """A digital float switch. `water_present()` is debounced and fail-safe."""

    def __init__(self, gpio, pull, high_means_water):
        self._pin = Pin(gpio, Pin.IN, _pull(pull))
        self._high_means_water = high_means_water

    def _raw_water_present(self):
        level = self._pin.value()
        return bool(level) == self._high_means_water

    def water_present(self):
        return self._raw_water_present()

    def stable_water_present(self, seconds):
        """Return the reading only if it holds steady for `seconds`.

        Raises SensorError if the switch keeps flipping (sloshing / bad wiring),
        so the caller falls back to the safe "do not pump" path.
        """
        deadline = time.ticks_add(time.ticks_ms(), int(seconds * 1000))
        first = self._raw_water_present()
        while time.ticks_diff(deadline, time.ticks_ms()) > 0:
            time.sleep_ms(100)
            if self._raw_water_present() != first:
                raise SensorError("float switch unstable")
        return first


class SoilMoisture:
    """Capacitive soil-moisture sensor. DISPLAY ONLY — never gates the pump."""

    def __init__(self, gpio, dry_raw, wet_raw, samples):
        self._adc = ADC(gpio)
        self._dry_raw = dry_raw
        self._wet_raw = wet_raw
        self._samples = max(1, samples)

    def read_raw(self):
        total = 0
        for _ in range(self._samples):
            total += self._adc.read_u16()
            time.sleep_ms(5)
        return total // self._samples

    def read_percent(self):
        """0% = dry, 100% = saturated, clamped. Returns None on a bad reading.

        Display-only, so we degrade to None instead of raising — a missing
        moisture % must never affect refill behaviour.
        """
        try:
            raw = self.read_raw()
        except Exception:
            return None
        span = self._dry_raw - self._wet_raw
        if span == 0:
            return None
        pct = (self._dry_raw - raw) * 100 // span
        if pct < 0:
            pct = 0
        elif pct > 100:
            pct = 100
        return pct


# --- Factory helpers wired from config -------------------------------------

def make_reservoir_float():
    return FloatSwitch(
        config.PIN_RESERVOIR_FLOAT,
        config.RESERVOIR_FLOAT_PULL,
        config.RESERVOIR_HIGH_MEANS_WATER,
    )


def make_external_bucket_float():
    if not config.ENABLE_EXTERNAL_BUCKET_SENSOR:
        return None
    return FloatSwitch(
        config.PIN_EXTERNAL_BUCKET_FLOAT,
        config.EXTERNAL_BUCKET_PULL,
        config.EXTERNAL_BUCKET_HIGH_MEANS_WATER,
    )


def make_soil_moisture():
    return SoilMoisture(
        config.PIN_SOIL_MOISTURE_ADC,
        config.SOIL_DRY_RAW,
        config.SOIL_WET_RAW,
        config.SOIL_SAMPLES,
    )
