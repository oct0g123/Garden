# config.py — all tunable constants and pin assignments for the smart planter.
#
# This is the ONE place to change wiring, thresholds, and timings. Nothing
# below is secret; WiFi credentials and webhook URLs live in secrets.py
# (copy secrets.example.py -> secrets.py) so they never get committed.

# ---------------------------------------------------------------------------
# Pin assignments  (Raspberry Pi Pico W)
# ---------------------------------------------------------------------------
# Internal reservoir float switch — THE pump trigger.
#   Wire so that water-present pulls the pin HIGH. With PULL_DOWN, an open
#   switch (no water touching the float) reads LOW = "low reservoir".
PIN_RESERVOIR_FLOAT = 15
RESERVOIR_FLOAT_PULL = "down"        # "down", "up", or "none"
RESERVOIR_HIGH_MEANS_WATER = True    # HIGH = water present at the float

# Relay that switches the pump.
PIN_RELAY = 16
RELAY_ACTIVE_HIGH = False            # most 1-ch relay boards are ACTIVE-LOW

# Soil moisture sensor — DISPLAY/MONITOR ONLY. Never gates the pump.
#   IMPORTANT: power this sensor from the Pico's 3V3(OUT) pin, not 5V, or its
#   analog output can exceed the ADC's 3.3V limit and damage the pin.
PIN_SOIL_MOISTURE_ADC = 26           # GP26 = ADC0

# External bucket float switch (optional, Phase 3). Empty bucket -> stop pump.
PIN_EXTERNAL_BUCKET_FLOAT = 14
EXTERNAL_BUCKET_PULL = "down"
EXTERNAL_BUCKET_HIGH_MEANS_WATER = True
ENABLE_EXTERNAL_BUCKET_SENSOR = False   # turn on in Phase 3 once wired

# Onboard status LED (Pico W uses the named pin "LED").
PIN_STATUS_LED = "LED"

# ---------------------------------------------------------------------------
# Refill behaviour
# ---------------------------------------------------------------------------
# Timed-dose strategy: when the float reads "low", run the pump for a fixed
# dose. The internal reservoir's OVERFLOW HOLE is the real "full" safety, so we
# do not (and with a single float, cannot) sense "full". Size PUMP_RUN_SECONDS
# to add a bit less than the reservoir's headroom.
PUMP_RUN_SECONDS = 8                  # one dose

# Debounce: the float must read "low" continuously for this long before we
# believe it, so a sloshing reservoir can't trigger phantom refills.
FLOAT_DEBOUNCE_SECONDS = 3

# After a dose, wait for water to settle/spread before re-reading the float.
SETTLE_WAIT_SECONDS = 20

# Main loop cadence.
LOOP_INTERVAL_SECONDS = 30

# ---------------------------------------------------------------------------
# Safety limits  (enforced inside pump.py — cannot be bypassed)
# ---------------------------------------------------------------------------
MAX_PUMP_RUNS_PER_DAY = 24            # rolling 24h cap; a spike means a leak/stuck float
MIN_SECONDS_BETWEEN_REFILLS = 60      # cooldown between activations
MAX_CONTINUOUS_PUMP_SECONDS = 15      # hard ceiling on a single activation

# ---------------------------------------------------------------------------
# Soil moisture calibration (display only — see calibrate.py)
# ---------------------------------------------------------------------------
SOIL_SAMPLES = 10                    # readings to average per measurement
SOIL_DRY_RAW = 50000                 # raw read_u16() with sensor in dry air
SOIL_WET_RAW = 20000                 # raw read_u16() with sensor in water

# ---------------------------------------------------------------------------
# Logging / persistence
# ---------------------------------------------------------------------------
EVENT_LOG_FILE = "events.jsonl"      # append-only event log on the Pico's flash
EVENT_HISTORY_MAX = 20               # events kept in memory for the dashboard

# ---------------------------------------------------------------------------
# WiFi / notifications (Phase 2/3) — pulled from secrets.py if present.
# ---------------------------------------------------------------------------
try:
    from secrets import WIFI_SSID, WIFI_PASSWORD
except ImportError:
    WIFI_SSID = ""
    WIFI_PASSWORD = ""

try:
    from secrets import WEBHOOK_URL
except ImportError:
    WEBHOOK_URL = ""                 # blank -> notifications skipped gracefully
