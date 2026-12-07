use crate::models::ValidationReport;

pub fn render_table(report: &ValidationReport) -> String {
    let s = &report.summary;
    let rows = vec![
        ("Status", report.status.to_string()),
        ("Container", report.container.label.to_string()),
        (
            "Freight Mode",
            format!(
                "{} ({:.0} kg/CBM)",
                report.mode.label, report.mode.volumetric_factor_kg_per_cbm
            ),
        ),
        (
            "Valid Cargo Lines / Boxes",
            format!("{} lines / {} boxes", s.valid_rows, s.total_boxes),
        ),
        (
            "Total Volume (CBM)",
            format!(
                "{:.2} / {:.1} CBM ({:.1}%)",
                s.total_cbm, report.container.max_volume_cbm, s.volume_utilization_pct
            ),
        ),
        (
            "Total Gross Weight",
            format!(
                "{:.1} / {:.1} kg ({:.1}%)",
                s.total_gross_weight_kg, report.container.max_payload_kg, s.weight_utilization_pct
            ),
        ),
        (
            "Volumetric Weight",
            format!("{:.1} kg", s.volumetric_weight_kg),
        ),
        (
            "Chargeable Weight",
            format!(
                "{:.1} kg (governed by {})",
                s.chargeable_weight_kg,
                s.billing_basis.to_uppercase()
            ),
        ),
    ];

    let mut out = String::from("boxcheck — Container & Packing List Summary\n");
    let sep = "+---------------------------+--------------------------------------+\n";
    out.push_str(sep);
    out.push_str("| Metric                    | Value                                |\n");
    out.push_str(sep);
    for (k, v) in rows {
        out.push_str(&format!("| {:<25} | {:<36} |\n", k, v));
    }
    out.push_str(sep);

    if !report.issues.is_empty() {
        out.push_str("\nIssues:\n");
        for issue in &report.issues {
            out.push_str(&format!(
                "- [{} · {}] {}\n",
                issue.scope, issue.field, issue.message
            ));
        }
    }
    out
}
