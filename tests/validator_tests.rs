use std::collections::HashSet;
use std::io::Cursor;
use std::path::Path;

use boxcheck::models::{ContainerType, FreightMode};
use boxcheck::validator::{validate_csv, validate_reader};

const HEADER: &str = "sku,description,boxes,length_cm,width_cm,height_cm,gross_weight_kg,hs_code\n";

#[test]
fn sample_data_passes_40hc_sea() {
    let report = validate_csv(
        Path::new("sample_data.csv"),
        ContainerType::Hc40,
        FreightMode::Sea,
    )
    .expect("sample_data.csv should open");
    assert!(report.is_valid());
    assert_eq!(report.summary.valid_rows, 5);
    assert_eq!(report.summary.total_boxes, 595);
    assert!((report.summary.total_gross_weight_kg - 14_980.0).abs() < 1e-6);
    assert_eq!(report.summary.billing_basis, "volumetric");
}

#[test]
fn high_density_cargo_hits_weight_limit_before_volume() {
    let csv_text = format!(
        "{HEADER}TILE-HVY,Dense Stone Slabs,10,100,100,50,29000,68029300\n"
    );
    let report = validate_reader(
        Cursor::new(csv_text),
        ContainerType::Dv20,
        FreightMode::Sea,
    );
    assert!(!report.is_valid());
    assert!(report.summary.total_cbm < ContainerType::Dv20.max_volume_cbm());
    assert_eq!(report.issues.len(), 1);
    assert_eq!(report.issues[0].scope, "container");
    assert_eq!(report.issues[0].field, "payload");
}

#[test]
fn low_density_cargo_hits_volume_limit_before_weight() {
    let csv_text = format!(
        "{HEADER}FOAM-BULK,Expanded Polystyrene Insulation,80,100,100,100,1200,39211100\n"
    );
    let report = validate_reader(
        Cursor::new(csv_text),
        ContainerType::Hc40,
        FreightMode::Sea,
    );
    assert!(!report.is_valid());
    assert!(report.summary.total_gross_weight_kg < ContainerType::Hc40.max_payload_kg());
    assert_eq!(report.issues.len(), 1);
    assert_eq!(report.issues[0].scope, "container");
    assert_eq!(report.issues[0].field, "volume");
}

#[test]
fn air_vs_sea_chargeable_weight() {
    let csv_text = format!(
        "{HEADER}CARGO-01,Machinery Spares,10,100,100,100,5000,84834000\n"
    );
    let sea = validate_reader(
        Cursor::new(csv_text.as_bytes()),
        ContainerType::Dv40,
        FreightMode::Sea,
    );
    let air = validate_reader(
        Cursor::new(csv_text.as_bytes()),
        ContainerType::Dv40,
        FreightMode::Air,
    );

    assert_eq!(sea.summary.volumetric_weight_kg, 10_000.0);
    assert_eq!(sea.summary.chargeable_weight_kg, 10_000.0);
    assert_eq!(sea.summary.billing_basis, "volumetric");

    assert_eq!(air.summary.volumetric_weight_kg, 1_670.0);
    assert_eq!(air.summary.chargeable_weight_kg, 5_000.0);
    assert_eq!(air.summary.billing_basis, "actual");
}

#[test]
fn row_hygiene_and_hs_code_validation() {
    let csv_text = format!(
        "{HEADER}\
        BAD-HS-SHORT,Short HS code,5,20,20,20,100,12345\n\
        BAD-HS-ALPHA,Alpha HS code,5,20,20,20,100,1234AB\n\
        BAD-HS-LONG,Too long HS code,5,20,20,20,100,12345678901\n\
        NO-DESC,,5,20,20,20,100,15092000\n\
        ZERO-DIM,Zero height box,5,20,20,0,100,15092000\n\
        NEG-WT,Negative weight,-2,20,20,20,-50,15092000\n\
        BAD-NUM,Non numeric,abc,20,20,20,100,15092000\n"
    );
    let report = validate_reader(
        Cursor::new(csv_text),
        ContainerType::Hc40,
        FreightMode::Sea,
    );
    assert!(!report.is_valid());
    let fields: HashSet<(&str, &str)> = report
        .issues
        .iter()
        .map(|i| (i.scope.as_str(), i.field.as_str()))
        .collect();
    assert!(fields.contains(&("row 2", "hs_code")));
    assert!(fields.contains(&("row 3", "hs_code")));
    assert!(fields.contains(&("row 4", "hs_code")));
    assert!(fields.contains(&("row 5", "description")));
    assert!(fields.contains(&("row 6", "height_cm")));
    assert!(fields.contains(&("row 7", "boxes")));
    assert!(fields.contains(&("row 7", "gross_weight_kg")));
    assert!(fields.contains(&("row 8", "boxes")));
}

#[test]
fn missing_required_columns_fails() {
    let csv_text = "sku,description,boxes\nA,Widget,10\n";
    let report = validate_reader(
        Cursor::new(csv_text),
        ContainerType::Hc40,
        FreightMode::Sea,
    );
    assert!(!report.is_valid());
    assert_eq!(report.issues[0].scope, "file");
    assert_eq!(report.issues[0].field, "header");
}
