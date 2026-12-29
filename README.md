
# Speedtest Tracker – Home Assistant Integration

Custom integration for Home Assistant that connects to the Speedtest Tracker API and exposes speed test results, statistics, and controls as sensors, binary sensors, and a button.

## Source project
https://github.com/alexjustesen/speedtest-tracker  
https://docs.speedtest-tracker.dev

---

## Languages

The integration's UI is available in:

- English (`en`)
- Czech (`cs`)
- German (`de`) — thanks to [@NHollmann](https://github.com/NHollmann) for contributing the translation!

Home Assistant picks the matching language automatically based on its own UI language, falling back to English.

---

<!-- ha-marketplace:exclude-start -->
## Installation

### Installation via the Home Assistant Marketplace / HACS

1. Open this repository in your Home Assistant. It is added as a custom repository if it is not in the catalog yet:

[![Open this repository in the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=metaathron&repository=ha-speedtest-tracker&category=integration)

2. Install the integration and restart Home Assistant.
3. Set up the integration using the UI:

[![Add Integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=speedtest_tracker)

### Manual Installation

1. Download `speedtest_tracker.zip` from the [latest release](https://github.com/metaathron/ha-speedtest-tracker/releases/latest).
2. Extract it to `custom_components/speedtest_tracker` in the configuration directory of Home Assistant.
3. Restart Home Assistant.
4. Set up the integration using the button above.
<!-- ha-marketplace:exclude-end -->

---

## Setup

1. Go to Settings → Devices & Services  
2. Click "Add Integration"  
3. Select **Speedtest Tracker**  
4. Enter:
   - Base URL (e.g. `https://your-instance`)
   - Bearer Token (see [Getting a Bearer Token](#getting-a-bearer-token) below)
   - Scan interval
   - Timeout
   - SSL verification (optional)
   - Webhook ID (a long random value is pre-filled — see [Webhook Setup](#webhook-setup))
   - Local network only (webhook calls from the internet are ignored)

---

## Getting a Bearer Token

The integration authenticates against your Speedtest Tracker instance using an API Bearer Token, generated from the Speedtest Tracker web UI (not from Home Assistant):

1. Log in to your Speedtest Tracker instance.
2. Open **Settings** → **API Tokens** (Personal Access Tokens).
3. Create a new token, e.g. `home-assistant`, and copy the generated value immediately — it is only shown once.
4. Paste this value into the **Bearer Token** field when setting up (or reconfiguring) the integration in Home Assistant.

Refer to the [Speedtest Tracker documentation](https://docs.speedtest-tracker.dev) if the exact location of the API Tokens page differs for your installed version.

---

## Features

- Latest speed test monitoring (download, upload, ping)
- Detailed latency and jitter metrics
- Packet loss tracking
- Server information (name, location, country, ISP)
- Historical statistics (avg/min/max)
- Long-term statistics in Home Assistant
- Manual test execution (button)
- Smart polling with retry logic
- Webhook support for instant updates
- Separation of current test and statistics into two devices

---

## Sensors

### Current / Last Test

- Download speed [Mbps]
- Upload speed [Mbps]
- Ping [ms]
- Packet loss [%]
- Ping jitter [ms]
- Download jitter [ms]
- Upload jitter [ms]
- Download latency (low / IQM / high) [ms]
- Upload latency (low / IQM / high) [ms]
- Download elapsed [ms]
- Upload elapsed [ms]
- Status (string)
- Last test time (as local time)
- Result URL
- Server (with attributes)

### Statistics

- Ping avg / min / max [ms]
- Download avg / min / max [Mbps]
- Upload avg / min / max [Mbps]
- Total results

---

## Binary Sensors

- Test running – on from the start of a test until its result is read. Tests started by the button are noticed right away, scheduled ones only if Home Assistant polls during them, so lower the scan interval (for example to 30 seconds) if you need them
- Healthy
- Scheduled

---

## Button

- Run speed test

---

## Polling & Webhook Behavior

Integration combines polling and webhook updates:

### Polling
- Runs at configured scan interval  
- If a test is in progress (`waiting`, `started`, `checking`, `benchmarking` or `running`):
  - values are **not overwritten**
  - retry is scheduled after **10 seconds**
  - retries continue until test completes  

### Manual test (button)
- After triggering a test:
  - refresh is scheduled after **10 seconds**
  - if still running → retry continues  

### Webhook
- When webhook is triggered:
  - integration performs immediate refresh  
- If webhook is missed (e.g. HA offline):
  - next polling cycle updates data  

This ensures:
- no data loss  
- no “N/A” states during running test  
- near real-time updates  

---

## Webhook Setup

The webhook lets Speedtest Tracker (or any external automation) tell Home Assistant to refresh immediately when a test finishes, instead of waiting for the next poll.

### Webhook ID

The Webhook ID is a configurable field in the config flow (both initial setup and reconfigure). A long, random value is pre-filled automatically, similar to how the spoolman-active integration handles its webhook ID — you can accept it as-is or replace it with your own value.

> **Security note:** the webhook endpoint is unauthenticated — anyone who knows the webhook ID can trigger it. Keep it a long, random string, don't share it publicly, and rotate it (via **Reconfigure**) if you suspect it has leaked.

If you're upgrading from an older version of this integration that already had an auto-generated webhook ID, that existing value is kept as-is and simply becomes editable — open **Reconfigure** if you want to change it, otherwise nothing changes for you.

### Local network only

With this option on, webhook calls from outside your local network are ignored. It is on for new installations. Entries created before the option existed keep accepting calls from anywhere, so nothing stops working after an update; turn it on in **Reconfigure** if Speedtest Tracker runs in your network.

### Finding the webhook URL

1. Open **Settings → Devices & Services → Speedtest Tracker**
2. Open the menu of the entry and choose **Reconfigure**
3. Copy the **Webhook ID** and close the dialog without saving

The ID is not shown anywhere else, because every user of Home Assistant can read the attributes of entities.

Webhook endpoint format:
```
/api/webhook/<webhook_id>
```

Full example:
```
https://homeassistant.local:8123/api/webhook/xxxxxxxxxxxxxxxx
```

Configure your Speedtest Tracker (or external automation) to call this URL when a test finishes.

---

## Timezone Configuration

Speedtest Tracker returns result timestamps (`updated_at`) as plain strings with no timezone offset — the actual moment they represent depends entirely on that **Speedtest Tracker instance's own `APP_TIMEZONE`** setting, which has nothing to do with the timezone your Home Assistant runs in. Speedtest Tracker defaults to `UTC` unless its operator configured it otherwise, and even then the setting isn't always applied consistently (see [alexjustesen/speedtest-tracker#1503](https://github.com/alexjustesen/speedtest-tracker/issues/1503)) — so this can't be auto-detected via the API.

To get an accurate **Last test time** sensor, open the integration's **Configure** (options) dialog and pick how to interpret those timestamps:

- **UTC** *(default)* — matches Speedtest Tracker's own default; use this unless you know your instance's `APP_TIMEZONE` was changed.
- **Local** — assumes the timestamps already match this Home Assistant's own configured timezone (this was the integration's old, hardcoded behavior).
- **Custom timezone…** — opens a searchable dropdown of IANA timezone names (e.g. `Europe/Prague`) so you can match whatever `APP_TIMEZONE` your Speedtest Tracker instance actually uses.

If unsure, check the `APP_TIMEZONE` / `DISPLAY_TIMEZONE` environment variables of your Speedtest Tracker deployment and pick the matching option here.

---

## Notes

- Statistics are separated into a dedicated device for clarity

---

## Support

If you find this integration useful, you can support the development:

[![Buy Me a Coffee](https://www.buymeacoffee.com/assets/img/custom_images/orange_img.png)](https://buymeacoffee.com/metaathron)

---

## License

This project is licensed under the MIT License.

Copyright (c) 2026 [metaathron](https://github.com/metaathron/)

You are free to use, modify, and distribute this software in accordance with the MIT License.

If you find this project useful, attribution and a link back to the original repository are appreciated:
<https://github.com/metaathron/ha-speedtest-tracker>
