# `boxcheck` — Rust CLI Packing List & Container Load Validator

A fast **Rust** CLI utility that parses a CSV packing list, validates ISO container payload/cubic limits, computes chargeable weight (`actual` vs. `volumetric`), and catches customs/data hygiene errors before port gate-in.

## Features
- **ISO Dry Container Limits:** `20dv` (`28,200 kg` / `33.2 CBM`), `40dv` (`26,700 kg` / `67.7 CBM`), `40hc` (`26,500 kg` / `76.4 CBM`).
- **Chargeable Weight:** LCL Sea (`CBM × 1,000 kg`) and Air (`CBM × 167 kg`).
- **Customs & Data Hygiene:** Validates 6–10 numeric digit `hs_code`, positive dimensions/weights, and required CSV columns.
- **Outputs & Exit Codes:** Crisp ASCII table or `--json` (`0` PASS, `1` FAIL, `2` missing/bad file).

## Quick Start
```bash
cargo run -- sample_data.csv --container 40hc --mode sea
cargo run -- sample_data.csv --container 20dv --mode air --json
cargo test
```
