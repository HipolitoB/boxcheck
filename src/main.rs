use std::path::PathBuf;
use std::process::ExitCode;

use clap::Parser;

use boxcheck::models::{ContainerType, FreightMode};
use boxcheck::output::render_table;
use boxcheck::validator::validate_csv;

#[derive(Parser, Debug)]
#[command(name = "boxcheck", about = "CLI Packing List & Container Load Validator")]
struct Args {
    /// Path to CSV packing list
    csv_path: PathBuf,

    /// ISO container type
    #[arg(long, value_enum, default_value_t = ContainerType::Hc40)]
    container: ContainerType,

    /// Freight mode for volumetric calculation
    #[arg(long, value_enum, default_value_t = FreightMode::Sea)]
    mode: FreightMode,

    /// Output JSON instead of ASCII table
    #[arg(long)]
    json: bool,
}

fn main() -> ExitCode {
    let args = Args::parse();

    let report = match validate_csv(&args.csv_path, args.container, args.mode) {
        Ok(r) => r,
        Err(e) => {
            eprintln!("Error reading '{}': {e}", args.csv_path.display());
            return ExitCode::from(2);
        }
    };

    if args.json {
        println!(
            "{}",
            serde_json::to_string_pretty(&report).expect("Failed to serialize report")
        );
    } else {
        print!("{}", render_table(&report));
    }

    if report.is_valid() {
        ExitCode::from(0)
    } else {
        ExitCode::from(1)
    }
}
