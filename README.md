# PoolSync - Home Assistant Custom Integration

Local-polling Home Assistant integration for AquaCal PoolSync bridges, ChlorSync devices, and heat pumps.

## Features

- GUI push-link onboarding
- Configurable polling and HTTP timeout
- Seasonal override that retains devices and entities while the controller is offline
- Multiple ChlorSync and heat-pump devices
- Persisted device topology for seasonal/offline restarts
- PoolSync, ChlorSync, and heat-pump diagnostics
- Temperature, flow, salinity, cell, fault, and connectivity sensors
- Chlorine output and boost controls
- Heat-pump climate entity, setpoint, and named mode selection
- Celsius and Fahrenheit Home Assistant configurations

## Installation

Install through HACS using this repository, or copy `custom_components/poolsync/`
into `<config>/custom_components/` and restart Home Assistant.

## Setup

1. Select **Settings > Devices & Services > Add Integration > PoolSync**.
2. Enter the local PoolSync base URL, such as `http://192.168.1.50`.
3. Press the LINK button on the PoolSync while onboarding is polling.
4. Complete setup.

The pairing flow stores the issued token and the same ephemeral user identifier
for subsequent API calls.

## Options

- **Poll interval**: API refresh interval, default 300 seconds.
- **HTTP request timeout**: Per-request timeout, default 30 seconds.
- **Seasonal override**: Keeps previously discovered devices/entities available
  when the controller is powered off or unreachable. Returned values remain
  stale until a successful update.

Seasonal override affects device communication failures only. Programming and
unexpected data errors still fail visibly.

## Diagnostics

Use **Download diagnostics** on the integration entry when troubleshooting.
Credentials are redacted. Diagnostics include refresh health, topology, stale
state, and the last PoolSync response.

## Releases

| Version | Highlights |
| --- | --- |
| 0.5.5 | Fix options/configuration flow compatibility with current Home Assistant releases |
| 0.5.4 | Seasonal override, persisted multi-device topology, diagnostics, select mode control, device grouping, release hardening, and manual refresh |
| 0.5.3 | Temperature unit corrections |
| 0.5.2 | Manifest and integration metadata updates |
| 0.5.1 | On-demand PoolSync refresh button |
| 0.5.0 | Experimental heat-pump support |
| 0.4.5 | Reliability and onboarding fixes |
| 0.4.4 | Sensors and ChlorSync controls |

## Acknowledgement

Onboarding research was inspired by work from [SOCBRIAN](https://github.com/socbrian/AP_PoolSync).
