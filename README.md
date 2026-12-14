# Airplast for Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![HACS Action](https://github.com/lrampazzo/airplast-ha/actions/workflows/hacs.yml/badge.svg)](https://github.com/lrampazzo/airplast-ha/actions/workflows/hacs.yml)
[![Hassfest](https://github.com/lrampazzo/airplast-ha/actions/workflows/hassfest.yml/badge.svg)](https://github.com/lrampazzo/airplast-ha/actions/workflows/hassfest.yml)
[![Tests](https://github.com/lrampazzo/airplast-ha/actions/workflows/tests.yml/badge.svg)](https://github.com/lrampazzo/airplast-ha/actions/workflows/tests.yml)

Control and monitor your **Airplast ventilation units** from [Home Assistant](https://www.home-assistant.io/).
The integration communicates with the Airplast AirApp cloud backend.

---

## Features

- **Sensors**: temperature, humidity, air quality, operating mode, fan speed, humidity level, filter status, signal strength, schedule state.
- **Binary sensors**: humidity alarm, night alarm (twilight triggered), turbo availability.
- **Selects**: operating mode, fan speed (including Turbo when supported), humidity level, twilight sensor sensitivity.
- **Switches**: buzzer (acoustic signal), weekly schedule mode.
- **Buttons**: filter reset.
- **Translations**: English and Italian entity and state labels.
- **Cloud polling**: configurable interval (default 60 s, minimum 30 s).
- **Config and reauth flow**: set up from the Home Assistant UI with automatic token refresh.
- **Diagnostics**: redacted diagnostic export for troubleshooting.

### Not included

BLE provisioning, device-local TCP, weekly timeslot editing, factory device reset, and house/zone management.

---

## Supported Device Types

Airplast units fall into two groups:

- **Ghost, Diamond, Icon** (`VMC_` prefix): alternating-flow ventilation units, often paired in Master/Slave groups or zones. Support all 12 operating modes.
- **Gemini** (`GMN_` prefix): simultaneous dual-flow ventilation units (intake and extraction at the same time in one unit), controlled individually. Support 9 operating modes (no Master/Slave flow modes and no Away Home).

---

## Requirements

- Home Assistant 2024.1 or later
- An active [Airplast AirApp](https://www.airplast.eu) account with at least one configured device

---

## Installation via HACS

1. Open HACS in Home Assistant.
2. Go to **Integrations -> ⋮ -> Custom repositories**.
3. Add `https://github.com/lrampazzo/airplast-ha` and select category **Integration**.
4. Search for **Airplast** and click **Download**.
5. Restart Home Assistant.

---

## Manual installation

```bash
git clone https://github.com/lrampazzo/airplast-ha.git
cp -r airplast-ha/custom_components/airplast <ha-config>/custom_components/airplast
# restart Home Assistant
```

---

## Configuration

1. Go to **Settings -> Devices & Services -> Add Integration**.
2. Search for **Airplast** and select it.
3. Enter your Airplast account **username** (email) and **password**.
4. Optionally override the backend URL (leave blank for `https://sede.airplast.eu:4521`).
5. Click **Submit**. The integration discovers your houses and devices and creates entities automatically.

### Options

Open the integration entry and click **Configure**:

| Option | Default | Minimum |
|---|---|---|
| Polling interval (seconds) | 60 | 30 |
| Verify TLS certificate | Enabled | - |

> Disable TLS verification only in development environments.

---

## Entities

Each Airplast device appears as one Home Assistant device identified by its serial number.

### Sensors (read-only)

| Entity | Unit / Values | Default | What it means |
|---|---|---|---|
| Temperature | °C | Enabled | Measured room temperature from the unit sensor. |
| Humidity | % | Enabled | Measured relative humidity in the room. |
| Air Quality | `VeryGood`, `Good`, `Medium`, `Poor`, `Bad` | Enabled | Indoor air quality level reported by the VOC/air sensor. |
| Operating Mode | See [Operating Modes](#operating-modes) | Enabled | Currently active operating mode reported by the unit. |
| Fan Speed | `Low`, `Medium`, `High`, `Night`, `Turbo` | Enabled | Current fan speed (`Night` is used automatically in Night mode or when Night Alarm triggers). |
| Humidity Level | `Dry`, `Normal`, `Moist` | Enabled | Active humidity target threshold (low / medium / high), not the measured `%`. |
| Filter Status | `Good`, `Medium`, `Bad` | Enabled | Filter wear state. When `Bad`, clean or replace the filter and press **Reset Filter**. |
| Signal Strength | dBm | Disabled | Wi-Fi / radio signal strength of the unit. |
| Schedule State | `NotAvailable`, `Off`, `On` | Disabled | Whether the weekly schedule is unsupported, off (manual), or active. |

### Binary Sensors (read-only)

| Entity | Device class | What it means |
|---|---|---|
| Humidity Alarm | `moisture` | **On** when room humidity exceeds the active **Humidity Level** threshold; triggers higher ventilation in `Auto` and `Surveillance`. |
| Night Alarm | - | **On** when the twilight sensor detects darkness (based on **Twilight Sensor** sensitivity). In `Smart` and `Auto`, the unit drops to quiet night speed. |
| Turbo Available | - | **On** when the unit supports the `Turbo` fan speed level. |

### Selects (controls)

| Entity | Options | When available | What it controls |
|---|---|---|---|
| Operating Mode | 12 modes (9 on Gemini) | Always (when online) | Switches the unit operating mode. |
| Fan Speed | `Low`, `Medium`, `High` (+ `Turbo` if available) | Only in modes with manual fan speed (`Manual Heat Recovery`, `Extraction`, `Intake`, `Master-Slave Flow`, `Slave-Master Flow`) | Sets the fixed fan speed. Disabled in automatic modes where the unit controls speed itself. |
| Humidity Level | `Dry`, `Normal`, `Moist` | Only in `Auto` and `Surveillance` | Sets the target humidity threshold that triggers **Humidity Alarm** and boosts ventilation (`Dry` = lower threshold, `Moist` = higher threshold). |
| Twilight Sensor | `Off`, `Low`, `Medium` | Only in `Smart` and `Auto` (if hardware sensor is present) | Sets the light sensor sensitivity for automatic night slowdown (**Night Alarm**). `Off` disables automatic night detection. |

### Switches (controls)

| Entity | When available | What it controls |
|---|---|---|
| Buzzer | When `buzzerEnabled` is reported | Turns the unit's acoustic beep on or off. |
| Schedule Mode | When `Schedule State` is `On` or `Off` | Switches between **Manual** mode (off) and **Weekly Scheduled** mode (on), using the timeslots saved on the Airplast backend. |

### Buttons (actions)

| Entity | What it does |
|---|---|
| Reset Filter | Resets the unit's filter timer/status after cleaning or replacing the filter. |

---

## Operating Modes

| Mode | Behavior | Fan Speed | Humidity Level | Twilight Sensor | Gemini |
|---|---|:-:|:-:|:-:|:-:|
| **Smart** (`Smart`) | Fully automatic heat recovery driven by air quality, humidity, and twilight sensors. | Auto | Auto | Yes | Yes |
| **Auto** (`Auto`) | Automatic heat recovery controlled by your chosen humidity threshold and twilight sensor. | Auto | Yes | Yes | Yes |
| **Manual Heat Recovery** (`ManualHeatRecovery`) | Alternating intake/extraction heat recovery at a fixed fan speed. | Yes | No | No | Yes |
| **Night** (`Night`) | Quiet minimum-speed heat recovery. | Auto (min) | No | No | Yes |
| **Away Home** (`AwayHome`) | Low-power maintenance ventilation while away. | Auto | No | No | No |
| **Surveillance** (`Surveillance`) | Standby mode; activates only when humidity exceeds the chosen threshold. | Auto | Yes | No | Yes |
| **Timed Extraction** (`TimedExpulsion`) | High-speed extraction for a fixed duration, then returns to the previous mode. | Auto (max) | No | No | Yes |
| **Extraction** (`Expulsion`) | Continuous air extraction without heat recovery at a fixed fan speed. | Yes | No | No | Yes |
| **Intake** (`Intake`) | Continuous air intake without heat recovery at a fixed fan speed. | Yes | No | No | Yes |
| **Master-Slave Flow** (`MasterSlaveFlow`) | Master intakes while Slaves extract (continuous cross-ventilation without heat recovery). | Yes | No | No | No |
| **Slave-Master Flow** (`SlaveMasterFlow`) | Slaves intake while Master extracts. | Yes | No | No | No |
| **Off** (`Off`) | Unit powered off. | No | No | No | Yes |

---

## Development

```bash
# install dependencies (aiohttp, pydantic v2, pytest)
pip install -e ".[dev]"

# validate compilation
python3 -m compileall custom_components

# regenerate models after a spec update
python3 openapi/generate_models.py
```

Copy `.env.example` to `.env` and fill in your credentials for manual testing (this file is gitignored):

```bash
cp .env.example .env
```

## Testing

The test suite has two layers:

1. Unit and mocked integration tests (`tests/client`, `tests/custom_components`) for CI.
2. Live API tests (`tests/integration`) marked with `live`, calling the real Airplast backend.

```bash
# default CI-safe tests
python3 -m pytest -m "not live" -v --tb=short

# live tests (requires AIRPLAST_USERNAME and AIRPLAST_PASSWORD)
python3 -m pytest tests/integration -m live -v --tb=short
```

Supported environment variables (also read from `.env`):

- `AIRPLAST_USERNAME`
- `AIRPLAST_PASSWORD`
- `AIRPLAST_BASE_URL` (optional, defaults to `https://sede.airplast.eu:4521`)
- `AIRPLAST_VERIFY_SSL` (optional, `true`/`false`, defaults to `true`)

---

## Contributing

Pull requests are welcome. Open an issue first for significant changes.

---

## License

Proprietary. All rights reserved.
