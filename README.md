# `boxcheck` — Rust CLI Packing List & Container Load Validator

A fast **Rust** CLI utility that parses a CSV packing list, validates ISO container payload/cubic limits, computes chargeable weight (`actual` vs. `volumetric`), and catches customs/data hygiene errors before port gate-in.

## Features
- **ISO Dry Container Limits:** `20dv` (`28,200 kg` / `33.2 CBM`), `40dv` (`26,700 kg` / `67.7 CBM`), `40hc` (`26,500 kg` / `76.4 CBM`).
- **Chargeable Weight:** LCL Sea (`CBM × 1,000 kg`) and Air (`CBM × 167 kg`).
- **Customs & Data Hygiene:** Validates 6–10 numeric digit `hs_code`, positive dimensions/weights, and required CSV columns.
- **Outputs & Exit Codes:** Crisp ASCII table or `--json` (`0` PASS, `1` FAIL, `2` missing/bad file).

## Quick Start & Sample Output
```bash
cargo run -- sample_data.csv --container 40hc --mode sea
cargo run -- sample_data.csv --container 20dv --mode air --json
cargo test
```

```text
boxcheck — Container & Packing List Summary
+---------------------------+--------------------------------------+
| Metric                    | Value                                |
+---------------------------+--------------------------------------+
| Status                    | PASS                                 |
| Container                 | 40' High Cube (40' HC)               |
| Freight Mode              | LCL Sea Freight (1000 kg/CBM)        |
| Valid Cargo Lines / Boxes | 5 lines / 595 boxes                  |
| Total Volume (CBM)        | 56.56 / 76.4 CBM (74.0%)             |
| Total Gross Weight        | 14,980.0 / 26,500.0 kg (56.5%)       |
| Volumetric Weight         | 56,557.0 kg                          |
| Chargeable Weight         | 56,557.0 kg (governed by VOLUMETRIC) |
+---------------------------+--------------------------------------+
```
