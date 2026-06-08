# Smart Self-Watering Herb Planter

WiFi-enabled wicking-bed planter for patio herbs, controlled by a **Raspberry Pi
Pico W** running **MicroPython**.

The wicking bed waters the plants *passively* by capillary action. The Pico's
only job is to **keep the planter's internal reservoir topped up** from a larger
external bucket: when the internal reservoir's float switch reads *low*, the Pico
runs a pump for a fixed dose to refill it. Soil moisture is read for **display
only** and never controls the pump.

## Status

| Phase | Scope | State |
|-------|-------|-------|
| **1** | Reservoir refill loop + safety limits, serial output | ✅ implemented |
| **2** | WiFi + web dashboard (`uasyncio`) | ⏳ planned |
| **3** | Soil-moisture display polish, empty-bucket detect, notifications | ⏳ planned |

## How the refill logic works (Phase 1)

1. Read the internal reservoir float switch (debounced — must hold steady for
   `FLOAT_DEBOUNCE_SECONDS`).
2. If it reads **low** *and* every safety limit allows it, run the pump for one
   timed **dose** (`PUMP_RUN_SECONDS`, hard-capped at `MAX_CONTINUOUS_PUMP_SECONDS`).
3. Wait `SETTLE_WAIT_SECONDS` for the water to spread, then loop again.
4. Read soil moisture for display/logging only.
5. Sleep `LOOP_INTERVAL_SECONDS`, repeat.

### Why timed dosing instead of "fill until full"

A single float switch can only sense **one** level — "low". It physically can't
detect "full". So instead of pumping until full (which would short-cycle the
moment water rose past the float), we pump a **fixed dose** and rely on the
internal reservoir's **overflow hole** as the real full-level safety. Size
`PUMP_RUN_SECONDS` so one dose adds a little less than the reservoir's headroom.

### Safety limits (enforced in `pump.py`, can't be bypassed)

- **`MAX_CONTINUOUS_PUMP_SECONDS`** — a single activation can never exceed this,
  even if the float is stuck "low" (stops the bucket draining onto the patio).
- **`MIN_SECONDS_BETWEEN_REFILLS`** — cooldown between activations.
- **`MAX_PUMP_RUNS_PER_DAY`** — rolling 24h cap; a spike means a leak or a stuck
  float. This count is persisted to flash, so it survives reboots/power blips.
- **External bucket empty** (Phase 3) → never run the pump (dry-running burns it
  out).
- **Any unreliable sensor reading → do not pump.** Fail safe, always.

## Hardware & wiring

| Component | Part | Pin | Notes |
|-----------|------|-----|-------|
| Microcontroller | Raspberry Pi Pico W | — | Powered via micro-USB |
| Internal reservoir level | Float switch (horizontal) | **GP15** | **Pump trigger.** HIGH = water present |
| Pump | 5V submersible mini pump | via relay | Refills internal reservoir |
| Relay | 5V 1-ch relay module | **GP16** | Active-LOW on most boards |
| Soil moisture | Capacitive (analog) | **GP26 / ADC0** | **Display only.** Power from **3V3**, see warning |
| External bucket level | Float switch (optional) | **GP14** | Phase 3; empty → stop pump |
| Status LED | Onboard "LED" | — | Heartbeat |
| Power | 5V 2.5A micro-USB supply | — | Pico + pump rail |

All pins/thresholds/timings live in **`config.py`** — that's the only file to
edit when you rewire or tune.

> ⚠️ **Power the capacitive soil sensor from the Pico's 3V3(OUT) pin, not 5V.**
> The Pico's ADC is 3.3V-max; a 5V-powered sensor can output more than that and
> damage GP26. (Soil moisture is display-only, so this isn't safety-critical to
> the pump — but it can fry the pin.)

> ⚠️ **Relay-at-boot:** the firmware drives the relay to its OFF state the instant
> `Pump` is constructed, and `RELAY_ACTIVE_HIGH = False` assumes an active-LOW
> board. If your pump twitches on at power-up, flip `RELAY_ACTIVE_HIGH` in
> `config.py` and confirm the de-energized relay state = pump off.

## Files

```
config.py          all pins, thresholds, timings  (edit this)
secrets.example.py copy -> secrets.py for WiFi/webhook (Phase 2/3)
sensors.py         float switches + soil moisture, debounced & fail-safe
pump.py            pump control + ALL safety limits
logger.py          event history in memory + events.jsonl on flash
main.py            Phase 1 blocking loop (entry point)
calibrate.py       soil-moisture calibration helper (run from REPL)
webserver.py       Phase 2 dashboard (placeholder)
notify.py          Phase 3 notifications (placeholder)
```

## Setup

### 1. Flash MicroPython onto the Pico W

1. Download the latest **Pico W** MicroPython `.uf2` from
   <https://micropython.org/download/RPI_PICO_W/>.
2. Hold **BOOTSEL**, plug in the Pico via USB; it mounts as a drive `RPI-RP2`.
3. Copy the `.uf2` onto it. The Pico reboots into MicroPython.

### 2. Copy the project onto the Pico

Use [Thonny](https://thonny.org/) (set interpreter to *MicroPython (Raspberry Pi
Pico)*) or `mpremote`:

```bash
mpremote connect auto fs cp config.py sensors.py pump.py logger.py main.py calibrate.py :
```

For Phase 1 you do **not** need `secrets.py`, `webserver.py`, or `notify.py`.

### 3. Calibrate the soil-moisture sensor (optional, display only)

From the REPL:

```python
>>> import calibrate
>>> calibrate.run()
```

Hold the sensor in **dry air** and note the `raw=` value → set `SOIL_DRY_RAW` in
`config.py`. Dip it in **water** and note `raw=` → set `SOIL_WET_RAW`. Ctrl-C to
stop.

### 4. Run

`main.py` runs automatically on boot. To run manually / watch output, open the
REPL and:

```python
>>> import main
>>> main.run()
```

You'll see refill events, suppressed-by-safety messages, and the soil-moisture
readout on serial.

## Phase 2 / 3 (coming next)

- **Phase 2:** set WiFi creds in `secrets.py`, the Pico connects on boot and
  serves a mobile-friendly dashboard (live status, refill history, **Refill Now**
  and **Pause/Resume**). Find the dashboard IP from the serial output at boot
  (printed after WiFi connects) or your router's client list, then browse to
  `http://<pico-ip>/`. Built on `uasyncio` so the refill loop and server coexist.
- **Phase 3:** empty-external-bucket detection + push notifications via a webhook
  (`WEBHOOK_URL` in `secrets.py`; blank = disabled), and optional light readout.
