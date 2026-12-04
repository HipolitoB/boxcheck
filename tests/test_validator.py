"""Unit tests for boxcheck models, validator rules, and CLI."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from boxcheck.cli import main
from boxcheck.models import ContainerType, FreightMode
from boxcheck.validator import validate_csv, validate_stream

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_CSV = REPO_ROOT / "sample_data.csv"

HEADER = "sku,description,boxes,length_cm,width_cm,height_cm,gross_weight_kg,hs_code\n"


class TestBoxcheckValidator(unittest.TestCase):
    def test_sample_data_passes_40hc_sea(self) -> None:
        report = validate_csv(SAMPLE_CSV, container=ContainerType.HC40, mode=FreightMode.SEA)
        self.assertTrue(report.is_valid)
        self.assertEqual(len(report.items), 5)
        self.assertEqual(report.total_boxes, 595)
        self.assertAlmostEqual(report.total_gross_weight_kg, 14_980.0)
        self.assertEqual(report.billing_basis, "volumetric")

    def test_high_density_cargo_hits_weight_limit_before_volume(self) -> None:
        csv_text = HEADER + "TILE-HVY,Dense Stone Slabs,10,100,100,50,29000,68029300\n"
        report = validate_stream(
            io.StringIO(csv_text), container=ContainerType.DV20, mode=FreightMode.SEA
        )
        self.assertFalse(report.is_valid)
        self.assertLess(report.total_cbm, ContainerType.DV20.max_volume_cbm)
        self.assertEqual(len(report.issues), 1)
        self.assertEqual(report.issues[0].scope, "container")
        self.assertEqual(report.issues[0].field, "payload")

    def test_low_density_cargo_hits_volume_limit_before_weight(self) -> None:
        csv_text = HEADER + "FOAM-BULK,Expanded Polystyrene Insulation,80,100,100,100,1200,39211100\n"
        report = validate_stream(
            io.StringIO(csv_text), container=ContainerType.HC40, mode=FreightMode.SEA
        )
        self.assertFalse(report.is_valid)
        self.assertLess(report.total_gross_weight_kg, ContainerType.HC40.max_payload_kg)
        self.assertEqual(len(report.issues), 1)
        self.assertEqual(report.issues[0].scope, "container")
        self.assertEqual(report.issues[0].field, "volume")

    def test_air_vs_sea_chargeable_weight(self) -> None:
        # 10 CBM, 5000 kg -> Sea (10*1000=10000 -> volumetric), Air (10*167=1670 -> actual)
        csv_text = HEADER + "CARGO-01,Machinery Spares,10,100,100,100,5000,84834000\n"
        sea = validate_stream(
            io.StringIO(csv_text), container=ContainerType.DV40, mode=FreightMode.SEA
        )
        air = validate_stream(
            io.StringIO(csv_text), container=ContainerType.DV40, mode=FreightMode.AIR
        )
        self.assertEqual(sea.volumetric_weight_kg, 10_000.0)
        self.assertEqual(sea.chargeable_weight_kg, 10_000.0)
        self.assertEqual(sea.billing_basis, "volumetric")

        self.assertEqual(air.volumetric_weight_kg, 1_670.0)
        self.assertEqual(air.chargeable_weight_kg, 5_000.0)
        self.assertEqual(air.billing_basis, "actual")

    def test_row_hygiene_and_hs_code_validation(self) -> None:
        csv_text = (
            HEADER
            + "BAD-HS-SHORT,Short HS code,5,20,20,20,100,12345\n"
            + "BAD-HS-ALPHA,Alpha HS code,5,20,20,20,100,1234AB\n"
            + "BAD-HS-LONG,Too long HS code,5,20,20,20,100,12345678901\n"
            + "NO-DESC,,5,20,20,20,100,15092000\n"
            + "ZERO-DIM,Zero height box,5,20,20,0,100,15092000\n"
            + "NEG-WT,Negative weight,-2,20,20,20,-50,15092000\n"
            + "BAD-NUM,Non numeric,abc,20,20,20,100,15092000\n"
        )
        report = validate_stream(io.StringIO(csv_text))
        self.assertFalse(report.is_valid)
        fields = {(issue.scope, issue.field) for issue in report.issues}
        self.assertIn(("row 2", "hs_code"), fields)
        self.assertIn(("row 3", "hs_code"), fields)
        self.assertIn(("row 4", "hs_code"), fields)
        self.assertIn(("row 5", "description"), fields)
        self.assertIn(("row 6", "height_cm"), fields)
        self.assertIn(("row 7", "boxes"), fields)
        self.assertIn(("row 7", "gross_weight_kg"), fields)
        self.assertIn(("row 8", "boxes"), fields)

    def test_missing_required_columns_fails(self) -> None:
        csv_text = "sku,description,boxes\nA,Widget,10\n"
        report = validate_stream(io.StringIO(csv_text))
        self.assertFalse(report.is_valid)
        self.assertEqual(report.issues[0].scope, "file")
        self.assertEqual(report.issues[0].field, "header")

    def test_cli_json_and_exit_codes(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code_ok = main([str(SAMPLE_CSV), "--container", "40hc", "--mode", "sea", "--json"])
        self.assertEqual(code_ok, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["status"], "PASS")
        self.assertEqual(payload["container"]["code"], "40hc")
        self.assertEqual(payload["summary"]["billing_basis"], "volumetric")

        # sample_data.csv exceeds 20' DV volume (55.7 > 33.2 CBM) -> exit 1
        buf_fail = io.StringIO()
        with redirect_stdout(buf_fail):
            code_fail = main([str(SAMPLE_CSV), "--container", "20dv"])
        self.assertEqual(code_fail, 1)
        self.assertIn("Over-volume load", buf_fail.getvalue())

        # Missing file -> exit 2
        code_missing = main([str(REPO_ROOT / "does_not_exist.csv")])
        self.assertEqual(code_missing, 2)


if __name__ == "__main__":
    unittest.main()
