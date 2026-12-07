use clap::ValueEnum;
use serde::Serialize;

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum ContainerType {
    #[value(name = "20dv")]
    Dv20,
    #[value(name = "40dv")]
    Dv40,
    #[value(name = "40hc")]
    Hc40,
}

impl ContainerType {
    pub fn code(self) -> &'static str {
        match self {
            Self::Dv20 => "20dv",
            Self::Dv40 => "40dv",
            Self::Hc40 => "40hc",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            Self::Dv20 => "20' Standard Dry Van (20' DV)",
            Self::Dv40 => "40' Standard Dry Van (40' DV)",
            Self::Hc40 => "40' High Cube (40' HC)",
        }
    }

    pub fn max_payload_kg(self) -> f64 {
        match self {
            Self::Dv20 => 28_200.0,
            Self::Dv40 => 26_700.0,
            Self::Hc40 => 26_500.0,
        }
    }

    pub fn max_volume_cbm(self) -> f64 {
        match self {
            Self::Dv20 => 33.2,
            Self::Dv40 => 67.7,
            Self::Hc40 => 76.4,
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum FreightMode {
    Sea,
    Air,
}

impl FreightMode {
    pub fn code(self) -> &'static str {
        match self {
            Self::Sea => "sea",
            Self::Air => "air",
        }
    }

    pub fn label(self) -> &'static str {
        match self {
            Self::Sea => "LCL Sea Freight",
            Self::Air => "Air Freight",
        }
    }

    pub fn volumetric_factor(self) -> f64 {
        match self {
            Self::Sea => 1_000.0,
            Self::Air => 167.0,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize)]
pub struct Issue {
    pub scope: String,
    pub field: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize)]
pub struct ContainerInfo {
    pub code: &'static str,
    pub label: &'static str,
    pub max_payload_kg: f64,
    pub max_volume_cbm: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct ModeInfo {
    pub code: &'static str,
    pub label: &'static str,
    pub volumetric_factor_kg_per_cbm: f64,
}

#[derive(Debug, Clone, Serialize)]
pub struct SummaryInfo {
    pub valid_rows: usize,
    pub total_boxes: u64,
    pub total_cbm: f64,
    pub volume_utilization_pct: f64,
    pub total_gross_weight_kg: f64,
    pub weight_utilization_pct: f64,
    pub volumetric_weight_kg: f64,
    pub chargeable_weight_kg: f64,
    pub billing_basis: &'static str,
}

#[derive(Debug, Clone, Serialize)]
pub struct ValidationReport {
    pub status: &'static str,
    pub container: ContainerInfo,
    pub mode: ModeInfo,
    pub summary: SummaryInfo,
    pub issues: Vec<Issue>,
}

impl ValidationReport {
    pub fn is_valid(&self) -> bool {
        self.issues.is_empty()
    }
}
