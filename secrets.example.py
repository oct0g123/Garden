# secrets.example.py — copy this to secrets.py and fill in your values.
#
#   cp secrets.example.py secrets.py
#
# secrets.py is gitignored so your credentials never get committed. Only the
# Phase 2 (WiFi) and Phase 3 (notifications) features need these; Phase 1 runs
# fine without a secrets.py at all.

WIFI_SSID = "your-wifi-name"
WIFI_PASSWORD = "your-wifi-password"

# Optional push-notification webhook (Phase 3). Leave blank to disable.
# Examples:
#   ntfy.sh     -> "https://ntfy.sh/your-unique-topic"
#   IFTTT       -> "https://maker.ifttt.com/trigger/EVENT/with/key/KEY"
WEBHOOK_URL = ""
