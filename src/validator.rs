use std::collections::HashMap;
use std::fs::File;
use std::io::Read;
use std::path::Path;

use crate::models::{
    ContainerInfo, ContainerType, FreightMode, Issue, ModeInfo, SummaryInfo, ValidationReport,
};

const REQUIRED_COLUMNS: [&str; 8] = [
    "sku",
    "description",
    "boxes",
    "length_cm",
    "width_cm",
    "height_cm",
    "gross_weight_kg",
    "hs_code",
];

fn round3(v: f64) -> f64 {
    (v * 1000.0).round() / 1000.0
}

fn round2(v: f64) -> f64 {
    (v * 100.0).round() / 100.0
}

pub fn validate_csv(
    path: &Path,
    container: ContainerType,
    mode: FreightMode,
) -> std::io::Result<ValidationReport> {
    let file = File::open(path)?;
    Ok(validate_reader(file, container, mode))
}

pub fn validate_reader<R: Read>(
    reader: R,
    container: ContainerType,
    mode: FreightMode,
) -> ValidationReport {
    let mut rdr = csv::ReaderBuilder::new().trim(csv::Trim::All).from_reader(reader);
    let mut issues: Vec<Issue> = Vec::new();
    let mut valid_rows: usize = 0;
    let mut total_boxes: u64 = 0;
    let mut total_cbm: f64 = 0.0;
    let mut total_gross_weight_kg: f64 = 0.0;

    let headers = match rdr.headers() {
        Ok(h) => h.clone(),
        Err(e) => {
            issues.push(Issue {
                scope: "file".to_string(),
                field: "header".to_string(),
                message: format!("Failed to read CSV headers: {e}"),
            });
            return build_report(container, mode, 0, 0, 0.0, 0.0, issues);
        }
    };

    let col_idx: HashMap<&str, usize> = headers
        .iter()
        .enumerate()
        .map(|(i, h)| (h, i))
        .collect();

    let missing: Vec<&str> = REQUIRED_COLUMNS
        .iter()
        .copied()
        .filter(|col| !col_idx.contains_key(col))
        .collect();

    if !missing.is_empty() {
        issues.push(Issue {
            scope: "file".to_string(),
            field: "header".to_string(),
            message: format!("Missing required columns: {}", missing.join(", ")),
        });
        return build_report(container, mode, 0, 0, 0.0, 0.0, issues);
    }

    for (idx, result) in rdr.records().enumerate() {
        let row_num = idx + 2; // 1-based header is row 1
        let scope = format!("row {row_num}");
        let record = match result {
            Ok(r) => r,
            Err(e) => {
                issues.push(Issue {
                    scope,
                    field: "row".to_string(),
                    message: format!("Malformed CSV row: {e}"),
                });
                continue;
            }
        };

        let get = |name: &str| -> &str {
            record.get(col_idx[name]).unwrap_or("").trim()
        };

        let mut row_ok = true;
        if get("sku").is_empty() {
            issues.push(Issue {
                scope: scope.clone(),
                field: "sku".to_string(),
                message: "Missing sku".to_string(),
            });
            row_ok = false;
        }
        if get("description").is_empty() {
            issues.push(Issue {
                scope: scope.clone(),
                field: "description".to_string(),
                message: "Missing description".to_string(),
            });
            row_ok = false;
        }

        let hs = get("hs_code");
        if !(6..=10).contains(&hs.len()) || !hs.chars().all(|c| c.is_ascii_digit()) {
            issues.push(Issue {
                scope: scope.clone(),
                field: "hs_code".to_string(),
                message: format!("Invalid hs_code '{hs}': must be 6-10 numeric digits"),
            });
            row_ok = false;
        }

        let boxes = match get("boxes").parse::<i64>() {
            Ok(v) if v > 0 => Some(v as u64),
            _ => {
                issues.push(Issue {
                    scope: scope.clone(),
                    field: "boxes".to_string(),
                    message: "boxes must be a positive integer".to_string(),
                });
                row_ok = false;
                None
            }
        };

        let mut parse_pos_f64 = |field: &str| -> Option<f64> {
            match get(field).parse::<f64>() {
                Ok(v) if v > 0.0 && v.is_finite() => Some(v),
                _ => {
                    issues.push(Issue {
                        scope: scope.clone(),
                        field: field.to_string(),
                        message: format!("{field} must be a positive number"),
                    });
                    row_ok = false;
                    None
                }
            }
        };

        let length_cm = parse_pos_f64("length_cm");
        let width_cm = parse_pos_f64("width_cm");
        let height_cm = parse_pos_f64("height_cm");
        let gross_weight_kg = parse_pos_f64("gross_weight_kg");

        if row_ok {
            if let (Some(b), Some(l), Some(w), Some(h), Some(wt)) =
                (boxes, length_cm, width_cm, height_cm, gross_weight_kg)
            {
                valid_rows += 1;
                total_boxes += b;
                total_cbm += (b as f64) * (l * w * h) / 1_000_000.0;
                total_gross_weight_kg += wt;
            }
        }
    }

    if total_gross_weight_kg > container.max_payload_kg() {
        let excess = total_gross_weight_kg - container.max_payload_kg();
        issues.push(Issue {
            scope: "container".to_string(),
            field: "payload".to_string(),
            message: format!(
                "Over-weight load: {:.1} kg exceeds {} max payload of {:.1} kg (+{:.1} kg)",
                total_gross_weight_kg,
                container.label(),
                container.max_payload_kg(),
                excess
            ),
        });
    }

    if total_cbm > container.max_volume_cbm() {
        let excess = total_cbm - container.max_volume_cbm();
        issues.push(Issue {
            scope: "container".to_string(),
            field: "volume".to_string(),
            message: format!(
                "Over-volume load: {:.2} CBM exceeds {} max volume of {:.1} CBM (+{:.2} CBM)",
                total_cbm,
                container.label(),
                container.max_volume_cbm(),
                excess
            ),
        });
    }

    build_report(
        container,
        mode,
        valid_rows,
        total_boxes,
        total_cbm,
        total_gross_weight_kg,
        issues,
    )
}

fn build_report(
    container: ContainerType,
    mode: FreightMode,
    valid_rows: usize,
    total_boxes: u64,
    total_cbm: f64,
    total_gross_weight_kg: f64,
    issues: Vec<Issue>,
) -> ValidationReport {
    let vol_weight = total_cbm * mode.volumetric_factor();
    let (chargeable, basis) = if vol_weight >= total_gross_weight_kg {
        (vol_weight, "volumetric")
    } else {
        (total_gross_weight_kg, "actual")
    };

    let vol_pct = (total_cbm / container.max_volume_cbm()) * 100.0;
    let wt_pct = (total_gross_weight_kg / container.max_payload_kg()) * 100.0;
    let status = if issues.is_empty() { "PASS" } else { "FAIL" };

    ValidationReport {
        status,
        container: ContainerInfo {
            code: container.code(),
            label: container.label(),
            max_payload_kg: container.max_payload_kg(),
            max_volume_cbm: container.max_volume_cbm(),
        },
        mode: ModeInfo {
            code: mode.code(),
            label: mode.label(),
            volumetric_factor_kg_per_cbm: mode.volumetric_factor(),
        },
        summary: SummaryInfo {
            valid_rows,
            total_boxes,
            total_cbm: round3(total_cbm),
            volume_utilization_pct: round2(vol_pct),
            total_gross_weight_kg: round2(total_gross_weight_kg),
            weight_utilization_pct: round2(wt_pct),
            volumetric_weight_kg: round2(vol_weight),
            chargeable_weight_kg: round2(chargeable),
            billing_basis: basis,
        },
        issues,
    }
}
