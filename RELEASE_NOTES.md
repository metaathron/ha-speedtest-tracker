## v1.6.0

### Added

- Binary sensor **Test running**. It notices tests started by the button right away and scheduled tests only if Home Assistant polls during them.
- Long-term statistics. Home Assistant now keeps the history of speeds, ping, latency, jitter and packet loss even after it deletes detailed history. They start with this version, older values are not added.

## v1.5.1

### Changed

- The declared minimum is Home Assistant 2025.8, which the options dialog has already needed.

## v1.5.0

### Breaking change

- The **Status** sensor no longer has the attributes `webhook_id` and `webhook_url`, because every user of Home Assistant could read them there. The webhook ID is in the **Reconfigure** dialog. The webhook itself keeps working.

### Fixes

- **Reconfigure** ignored a changed timeout and **Verify SSL** once the options had been saved.
- Time zone files are no longer read in the event loop.
- The sensors no longer lose their values while a test is waiting or being prepared.

## v1.4.0

### New

- When Speedtest Tracker refuses the Bearer token, Home Assistant asks for a new one.
- Diagnostics can be downloaded from the page of the integration. IP addresses, the provider and the token are hidden.
- Option **Local network only** ignores webhook calls from the internet. It is on for new installations; existing ones keep accepting all calls until you turn it on in **Reconfigure**.
- The name of the **Run test** button is translated (Czech, German).

### Changed

- The Bearer token field hides the token; the eye icon shows it.
- Added the category shown in the Home Assistant Marketplace.

### Development

- The installation steps in the README are hidden in the Home Assistant Marketplace.
- Tightened the permissions of the GitHub workflows, pinned the actions they use and added a security policy.
- Added linting and checks of the release package and translations.

## v1.3.1

### Fixes

- Declare the missing `webhook` dependency in `manifest.json`, so Home Assistant sets up the webhook component before this integration.

### Packaging

- Releases now include `speedtest_tracker.zip`, and HACS installs the integration from it.

### Development

- Added a pytest suite (API client, config/options flow, coordinator retry, setup/unload/webhook) with instructions in the README.
- Added a CI test workflow (Python 3.14).
- Added Dependabot; `habluetooth` updates are ignored until the test tooling supports version 8+.
- Bumped `actions/checkout` to v7 and `actions/setup-python` to v7.

## v1.3.0

### Changed

- Internal: config entry data now lives in `ConfigEntry.runtime_data`
  instead of `hass.data[DOMAIN]`, matching current Home Assistant
  guidance. No user-visible change.
- manifest.json now declares `integration_type: hub`.

### Fixed

- Brand icon was 96x96, below the minimum size required for listing
  in the Home Assistant brands/marketplace catalog. Resized to 256x256.

### Added

- German translation of the integration UI, contributed by @NHollmann.
- README now documents the available languages (English, Czech, German).

### Upgrade notes

No configuration changes. Update through HACS and restart Home Assistant.

## v1.2.1

### Fixed

- Thread-safety error after pressing **Run test**: the delayed refresh callback ran in an executor thread and called `hass.async_create_task` outside the Home Assistant event loop. The refresh never executed, which left statistics `unknown` after a new speed test. The callback is now a coroutine that awaits the refresh directly. Fixes #2 and #3.

### Upgrade notes

No configuration changes. Update through HACS and restart Home Assistant.

Thanks to @Tebrox and @M4ttAo for the reports and the root-cause analysis.

## v1.2.0

### Added

- Configurable **Speedtest Tracker timezone** (Settings → Devices &
  Services → Speedtest Tracker → Configure): choose UTC (new default),
  Local (previous behavior), or a specific IANA timezone, to correctly
  interpret the `Last test time` sensor regardless of how your
  Speedtest Tracker instance is configured.
- README section explaining why the correct timezone can't be
  auto-detected and how to determine which option to pick.

### Fixed

- `Last test time` could be off by several hours whenever a Speedtest
  Tracker instance's own `APP_TIMEZONE` didn't happen to match the
  Home Assistant instance's configured timezone — previously the
  integration silently assumed they were always the same.

### Notes

- Existing installations keep working as before: no action needed
  unless your `Last test time` looks off, in which case switch the new
  option to `UTC` or your Speedtest Tracker's actual `APP_TIMEZONE`.

## v1.1.0

### Added

- Webhook ID is now configurable during setup and via Reconfigure,
  pre-filled with a secure random value you can keep or replace.
  Existing installations keep their current webhook ID automatically.
- Czech translation of the integration (config flow, options, entities).
- New "Getting a Bearer Token" guide in the README.

### Improved

- Setup/Reconfigure errors are now specific instead of one generic
  message: unreachable host, SSL certificate problem, invalid/missing
  Bearer token, and forbidden (valid token without permission) are now
  reported separately, in both English and Czech.

## v1.0.0

Initial release
