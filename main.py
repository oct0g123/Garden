# main.py — entry point.
#
# Phase 1: a dead-simple blocking loop. Read the internal reservoir float; if
# it's low (and safe), dose the pump to top it up. Read soil moisture for
# display only. No WiFi, no async — that arrives in Phase 2.

import time
from machine import Pin

import config
import sensors
import pump as pump_mod
from logger import EventLog


def _heartbeat(led):
    led.toggle()


def run():
    print("Smart planter — Phase 1 (refill-on-low-reservoir)")

    led = Pin(config.PIN_STATUS_LED, Pin.OUT)
    led.on()

    event_log = EventLog()
    pump = pump_mod.Pump(event_log)             # forces relay OFF on construct
    reservoir = sensors.make_reservoir_float()
    bucket = sensors.make_external_bucket_float()   # None unless enabled
    soil = sensors.make_soil_moisture()

    print("Init OK. Refills in last 24h: %d" % pump.refills_today())

    while True:
        _heartbeat(led)

        result = pump.request_refill(reservoir, bucket)
        if result == pump_mod.REFILL_DONE:
            print("Refilled. Settling for %ds..." % config.SETTLE_WAIT_SECONDS)
            time.sleep(config.SETTLE_WAIT_SECONDS)
        elif result == pump_mod.REFILL_SENSOR_ERROR:
            print("Sensor error -> holding (no pump).")
        elif result == pump_mod.REFILL_BUCKET_EMPTY:
            print("External bucket empty -> pump disabled.")
        elif result in (pump_mod.REFILL_COOLDOWN, pump_mod.REFILL_DAILY_CAP):
            print("Refill suppressed by safety limit: %s" % result)
        # REFILL_NOT_LOW is the normal idle case — stay quiet.

        # Soil moisture: display/log only. Never affects the pump.
        moisture = soil.read_percent()
        if moisture is not None:
            print("Soil moisture: %d%%" % moisture)
        else:
            print("Soil moisture: (read failed)")

        time.sleep(config.LOOP_INTERVAL_SECONDS)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        # Make sure we never exit to the REPL with the pump energised.
        try:
            Pin(config.PIN_RELAY, Pin.OUT).value(
                1 if not config.RELAY_ACTIVE_HIGH else 0
            )
        except Exception:
            pass
        print("Stopped.")
