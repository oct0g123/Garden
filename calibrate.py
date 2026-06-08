# calibrate.py — soil-moisture calibration helper (display only).
#
# Run this from the REPL/Thonny, NOT as part of normal operation:
#
#   >>> import calibrate
#   >>> calibrate.run()
#
# It streams the raw averaged ADC value. Hold the sensor in dry air to read
# SOIL_DRY_RAW, then dip it in water to read SOIL_WET_RAW, and copy both numbers
# into config.py. Ctrl-C to stop.

import time

import config
import sensors


def run():
    soil = sensors.make_soil_moisture()
    print("Soil moisture calibration. Ctrl-C to stop.")
    print("  Dry air  -> record as SOIL_DRY_RAW")
    print("  In water -> record as SOIL_WET_RAW")
    print("Current config: DRY_RAW=%d  WET_RAW=%d\n"
          % (config.SOIL_DRY_RAW, config.SOIL_WET_RAW))
    try:
        while True:
            raw = soil.read_raw()
            pct = soil.read_percent()
            pct_str = "%d%%" % pct if pct is not None else "n/a"
            print("raw=%6d   (with current calibration: %s)" % (raw, pct_str))
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nDone.")


if __name__ == "__main__":
    run()
