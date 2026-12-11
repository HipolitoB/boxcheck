# boxcheck

## About

`boxcheck` is a fast Rust CLI utility that parses CSV packing lists, validates ISO dry container payload and cubic limits, computes chargeable weight (`actual` vs. `volumetric`), and catches customs and data hygiene issues before port gate-in.

## Features

- **ISO Dry Container Validation:** Checks total gross weight and cubic volume against `20dv` (`28,200 kg` / `33.2 CBM`), `40dv` (`26,700 kg` / `67.7 CBM`), and `40hc` (`26,500 kg` / `76.4 CBM`) limits.
- **Chargeable Weight Calculation:** Computes billing basis for LCL Sea (`CBM * 1,000 kg`) and Air Freight (`CBM * 167 kg`).
- **Customs & Data Hygiene:** Verifies 6-10 numeric digit `hs_code` values, positive box counts and dimensions, and required CSV headers.
- **Pipeline-Friendly Output:** Renders an ASCII summary table by default or structured `--json`, returning exit code `0` (`PASS`), `1` (`FAIL`), or `2` (file error).

## How to Use

### Build & Run

```bash
cargo run -- sample_data.csv --container 40hc --mode sea
cargo run -- sample_data.csv --container 20dv --mode air --json
```

### Tests

```bash
cargo test
```
