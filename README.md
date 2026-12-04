# `boxcheck` — CLI Packing List & Container Load Validator

A fast, **zero-dependency** Python CLI utility that parses a CSV packing list, validates ISO container payload/cubic limits, computes chargeable weight (`actual` vs. `volumetric`), and catches customs/data hygiene errors before port gate-in.

Built using only the Python standard library (`argparse`, `csv`, `dataclasses`, `enum`, `json`, `re`, `unittest`).

## Features

- **Container Fit & Payload Check:** Compares total cubic volume (`CBM`) and total gross weight (`kg`) against standard ISO dry containers:
  - `20dv` — 20' Standard Dry Van (`28,200 kg` max payload / `33.2 CBM`)
  - `40dv` — 40' Standard Dry Van (`26,700 kg` max payload / `67.7 CBM`)
  - `40hc` — 40' High Cube (`26,500 kg` max payload / `76.4 CBM`)
- **Chargeable Weight Calculation:** Compares actual gross weight against volumetric weight:
  - **LCL Sea Freight (`--mode sea`):** `CBM × 1,000 kg`
  - **Air Freight (`--mode air`):** `CBM × 167 kg`
- **Data Hygiene & Customs Sanity Checks:**
  - Validates `hs_code` is **6–10 numeric digits**
  - Ensures `boxes`, `length_cm`, `width_cm`, `height_cm`, and `gross_weight_kg` are positive
  - Catches missing `sku` or `description` fields and missing CSV columns
- **Terminal & Pipeline Output:** Crisp ASCII summary table by default, plus `--json` for CI/automation pipelines (`exit 0` on `PASS`, `exit 1` on `FAIL`, `exit 2` on missing file).

## Quick Start

Requires Python `>= 3.10` with **no third-party packages**:

```bash
# Run directly from source
python -m boxcheck sample_data.csv --container 40hc --mode sea

# Or install locally in editable mode to get the `boxcheck` command
pip install -e .
boxcheck sample_data.csv --container 40hc --mode sea
```

### Sample Output (Text)

```text
$ python -m boxcheck sample_data.csv --container 40hc --mode sea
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

### Sample Output (`--json` & Container Limit Check)

```text
$ python -m boxcheck sample_data.csv --container 20dv --mode air --json
{
  "status": "FAIL",
  "container": {
    "code": "20dv",
    "label": "20' Standard Dry Van (20' DV)",
    "max_payload_kg": 28200.0,
    "max_volume_cbm": 33.2
  },
  "mode": {
    "code": "air",
    "label": "Air Freight",
    "volumetric_factor_kg_per_cbm": 167.0
  },
  "summary": {
    "valid_rows": 5,
    "total_boxes": 595,
    "total_cbm": 56.557,
    "volume_utilization_pct": 170.35,
    "total_gross_weight_kg": 14980.0,
    "weight_utilization_pct": 53.12,
    "volumetric_weight_kg": 9445.01,
    "chargeable_weight_kg": 14980.0,
    "billing_basis": "actual"
  },
  "issues": [
    {
      "scope": "container",
      "field": "volume",
      "message": "Over-volume load: 56.56 CBM exceeds 20' Standard Dry Van (20' DV) max volume of 33.2 CBM (+23.36 CBM)"
    }
  ]
}
```

## Project Structure

```text
boxcheck/
├── .github/workflows/ci.yml   # GitHub Actions unittest + CLI smoke checks
├── boxcheck/
│   ├── __init__.py
│   ├── __main__.py            # `python -m boxcheck` entry point
│   ├── cli.py                 # argparse flags, ASCII table, and JSON rendering
│   ├── models.py              # ContainerType, FreightMode, CargoItem, ValidationReport
│   └── validator.py           # CSV parsing, CBM math, chargeable weight, row rules
├── tests/
│   └── test_validator.py      # Unit tests for density limits, modes, hygiene, and CLI
├── pyproject.toml
├── sample_data.csv            # Generic dummy cargo (olive oil, ceramic tiles, wine, corks, jars)
└── README.md
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```
