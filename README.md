# Hydrothermique

Home Assistant custom integration that tells you, per room, where you sit on
the hygrothermal comfort chart and which risks (dryness, mould, dust mites) are
elevated.

It reads any existing temperature + relative-humidity sensors you already have
and produces:

- a **comfort zone** sensor: `comfort`, `dry`, `mold_risk`, `dust_mite_risk`,
  `cold`, `hot`, `borderline`, `unknown`
- a derived **absolute humidity** sensor (g of water per kg of dry air)
- a derived **dew point** sensor
- binary sensors for **mold risk**, **dust mite risk**, **dryness risk**

## Why these zones?

The classifier mirrors the *Confort thermique — Zone de confort
Hygrothermique* chart, with thresholds taken from:

| Zone | Threshold | Source |
|---|---|---|
| Comfort | 19–25 °C, 40–60 % RH | ASHRAE 55 / EPA *Indoor Air Quality* |
| Dryness | RH < 30 % | EPA, Cleveland Clinic, Sterling et al. |
| Mold / micro-fungi risk | RH > 70 % sustained | EPA *Mold Course*; Dannemiller et al. 2017 (Indoor Air) |
| Dust mite risk | RH > 50 % and 20–25 °C sustained | LBL IAQ, Arlian 2002 |

The risk flags require the condition to hold for a configurable window (30 min
by default) so that a hot shower or a brief window-open doesn't trip them.

## Installation

### HACS (recommended)

1. HACS → Integrations → ⋮ → *Custom repositories* → add this repo as type
   "Integration".
2. Install **Hydrothermique**, restart Home Assistant.
3. Settings → *Devices & Services* → *Add Integration* → search
   "Hydrothermique".

### Manual

Copy `custom_components/hydrothermique/` into your Home Assistant
`config/custom_components/` folder and restart.

## Configuration

Each instance of the integration represents **one room**. The onboarding form
asks for:

- a room name (e.g. *Living room*)
- a **temperature** sensor entity (filtered by `device_class: temperature`)
- a **humidity** sensor entity (filtered by `device_class: humidity`)

To add another room, go to *Devices & Services* → *Hydrothermique* → *Add
entry*.

## Development

This project uses [uv](https://docs.astral.sh/uv/).

```sh
uv sync                # install dev deps
uv run pytest          # run tests
uv run ruff check .    # lint
```

## License

MIT — see [LICENSE](LICENSE).
