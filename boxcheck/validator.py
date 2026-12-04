"""CSV parsing, CBM math, chargeable weight, and customs validation rules."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import TextIO

from boxcheck.models import (
    CargoItem,
    ContainerType,
    FreightMode,
    ValidationIssue,
    ValidationReport,
)

REQUIRED_COLUMNS = (
    "sku",
    "description",
    "boxes",
    "length_cm",
    "width_cm",
    "height_cm",
    "gross_weight_kg",
    "hs_code",
)

HS_CODE_PATTERN = re.compile(r"^\d{6,10}$")


def _parse_positive_int(
    raw: str, row_num: int, field: str, issues: list[ValidationIssue]
) -> int | None:
    text = (raw or "").strip()
    try:
        value = int(text)
    except ValueError:
        issues.append(ValidationIssue(f"row {row_num}", field, f"Expected integer, got '{text}'"))
        return None
    if value <= 0:
        issues.append(ValidationIssue(f"row {row_num}", field, f"Must be > 0, got {value}"))
        return None
    return value


def _parse_positive_float(
    raw: str, row_num: int, field: str, issues: list[ValidationIssue]
) -> float | None:
    text = (raw or "").strip()
    try:
        value = float(text)
    except ValueError:
        issues.append(ValidationIssue(f"row {row_num}", field, f"Expected number, got '{text}'"))
        return None
    if value <= 0:
        issues.append(ValidationIssue(f"row {row_num}", field, f"Must be > 0, got {value}"))
        return None
    return value


def validate_stream(
    stream: TextIO,
    container: ContainerType = ContainerType.HC40,
    mode: FreightMode = FreightMode.SEA,
) -> ValidationReport:
    """Parse and validate a packing list CSV from an open text stream."""
    report = ValidationReport(container=container, mode=mode)
    reader = csv.DictReader(stream)

    if not reader.fieldnames:
        report.issues.append(
            ValidationIssue("file", "header", "CSV file is empty or missing header row")
        )
        return report

    normalized_headers = [h.strip() for h in reader.fieldnames if h is not None]
    missing = [col for col in REQUIRED_COLUMNS if col not in normalized_headers]
    if missing:
        report.issues.append(
            ValidationIssue("file", "header", f"Missing required columns: {', '.join(missing)}")
        )
        return report

    for row_num, raw_row in enumerate(reader, start=2):
        row = {(k.strip() if k else ""): (v or "") for k, v in raw_row.items()}
        row_issues: list[ValidationIssue] = []

        sku = row.get("sku", "").strip()
        if not sku:
            row_issues.append(ValidationIssue(f"row {row_num}", "sku", "SKU is required"))

        description = row.get("description", "").strip()
        if not description:
            row_issues.append(
                ValidationIssue(f"row {row_num}", "description", "Description is missing")
            )

        boxes = _parse_positive_int(row.get("boxes", ""), row_num, "boxes", row_issues)
        length_cm = _parse_positive_float(
            row.get("length_cm", ""), row_num, "length_cm", row_issues
        )
        width_cm = _parse_positive_float(row.get("width_cm", ""), row_num, "width_cm", row_issues)
        height_cm = _parse_positive_float(
            row.get("height_cm", ""), row_num, "height_cm", row_issues
        )
        gross_weight_kg = _parse_positive_float(
            row.get("gross_weight_kg", ""), row_num, "gross_weight_kg", row_issues
        )

        hs_code = row.get("hs_code", "").strip()
        if not HS_CODE_PATTERN.match(hs_code):
            row_issues.append(
                ValidationIssue(
                    f"row {row_num}",
                    "hs_code",
                    f"HS code must be 6-10 numeric digits, got '{hs_code}'",
                )
            )

        if row_issues:
            report.issues.extend(row_issues)
        else:
            assert boxes is not None
            assert length_cm is not None
            assert width_cm is not None
            assert height_cm is not None
            assert gross_weight_kg is not None
            report.items.append(
                CargoItem(
                    row_number=row_num,
                    sku=sku,
                    description=description,
                    boxes=boxes,
                    length_cm=length_cm,
                    width_cm=width_cm,
                    height_cm=height_cm,
                    gross_weight_kg=gross_weight_kg,
                    hs_code=hs_code,
                )
            )

    if not report.items and not report.issues:
        report.issues.append(ValidationIssue("file", "rows", "Packing list contains no cargo rows"))
        return report

    _check_container_limits(report)
    return report


def _check_container_limits(report: ValidationReport) -> None:
    if report.total_gross_weight_kg > report.container.max_payload_kg:
        excess = report.total_gross_weight_kg - report.container.max_payload_kg
        report.issues.append(
            ValidationIssue(
                "container",
                "payload",
                (
                    f"Overweight load: {report.total_gross_weight_kg:,.1f} kg exceeds "
                    f"{report.container.label} max payload of {report.container.max_payload_kg:,.1f} kg "
                    f"(+{excess:,.1f} kg)"
                ),
            )
        )

    if report.total_cbm > report.container.max_volume_cbm:
        excess = report.total_cbm - report.container.max_volume_cbm
        report.issues.append(
            ValidationIssue(
                "container",
                "volume",
                (
                    f"Over-volume load: {report.total_cbm:.2f} CBM exceeds "
                    f"{report.container.label} max volume of {report.container.max_volume_cbm:.1f} CBM "
                    f"(+{excess:.2f} CBM)"
                ),
            )
        )


def validate_csv(
    csv_path: str | Path,
    container: ContainerType = ContainerType.HC40,
    mode: FreightMode = FreightMode.SEA,
) -> ValidationReport:
    """Read and validate a packing list CSV file from disk."""
    path = Path(csv_path)
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return validate_stream(handle, container=container, mode=mode)
