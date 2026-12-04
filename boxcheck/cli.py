"""Command-line interface and ASCII / JSON output rendering for boxcheck."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from boxcheck.models import ContainerType, FreightMode, ValidationReport
from boxcheck.validator import validate_csv


def _render_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    def fmt_row(cells: list[str]) -> str:
        return "| " + " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(cells)) + " |"

    border = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    lines = [border, fmt_row(headers), border]
    for row in rows:
        lines.append(fmt_row(row))
    lines.append(border)
    return "\n".join(lines)


def format_text_report(report: ValidationReport) -> str:
    status = "PASS" if report.is_valid else "FAIL"
    summary_rows = [
        ["Status", status],
        ["Container", report.container.label],
        ["Freight Mode", f"{report.mode.label} ({int(report.mode.volumetric_factor)} kg/CBM)"],
        ["Valid Cargo Lines / Boxes", f"{len(report.items)} lines / {report.total_boxes:,} boxes"],
        [
            "Total Volume (CBM)",
            f"{report.total_cbm:.2f} / {report.container.max_volume_cbm:.1f} CBM "
            f"({report.volume_utilization_pct:.1f}%)",
        ],
        [
            "Total Gross Weight",
            f"{report.total_gross_weight_kg:,.1f} / {report.container.max_payload_kg:,.1f} kg "
            f"({report.weight_utilization_pct:.1f}%)",
        ],
        ["Volumetric Weight", f"{report.volumetric_weight_kg:,.1f} kg"],
        [
            "Chargeable Weight",
            f"{report.chargeable_weight_kg:,.1f} kg (governed by {report.billing_basis.upper()})",
        ],
    ]

    out = ["boxcheck — Container & Packing List Summary", _render_table(["Metric", "Value"], summary_rows)]

    if report.issues:
        issue_rows = [[i.scope, i.field, i.message] for i in report.issues]
        out.append("")
        out.append(f"Validation Issues ({len(report.issues)})")
        out.append(_render_table(["Scope", "Field", "Message"], issue_rows))

    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="boxcheck",
        description="Validate CSV packing lists against ISO container limits, chargeable weight, and customs rules.",
    )
    parser.add_argument("csv_file", type=Path, help="Path to the packing list CSV file")
    parser.add_argument(
        "--container",
        default="40hc",
        choices=[c.code for c in ContainerType],
        help="ISO container type (default: 40hc)",
    )
    parser.add_argument(
        "--mode",
        default="sea",
        choices=[m.code for m in FreightMode],
        help="Freight mode for volumetric weight: sea (1000 kg/CBM) or air (167 kg/CBM) (default: sea)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Output machine-readable JSON for CI/pipeline integration",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.csv_file.exists():
        print(f"Error: file not found: {args.csv_file}", file=sys.stderr)
        return 2

    container = ContainerType.from_code(args.container)
    mode = FreightMode.from_code(args.mode)
    report = validate_csv(args.csv_file, container=container, mode=mode)

    if args.as_json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(format_text_report(report))

    return 0 if report.is_valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
