"""CLI behavior tests: explicit metadata, safe writes and isolated batches."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from belgium_kpi.cli import main


PARAMETERS = ["--reporting-date", "2026-09-30", "--currency", "EUR", "--country", "Belgium", "--stock-year", "2026", "--amount-unit", "units"]


def fake_report(partial=False):
    return {
        "completeness": {"status": "partial" if partial else "complete", "unavailable_cells": ["KPI_2!C20"] if partial else [], "missing_manual_inputs": ["KPI_2!C20"] if partial else []},
        "source": {"statistics": {"records": 3}},
    }


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.input = self.root / "source.xlsx"
        self.input.write_bytes(b"input is mocked by calculation tests")
        self.output = self.root / "result.json"

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, argv):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([str(x) for x in argv])

    @patch("belgium_kpi.cli.calculate", return_value=fake_report())
    def test_single_report_and_explicit_overwrite(self, calculate):
        argv = [self.input, "--output", self.output, *PARAMETERS]
        self.assertEqual(self.call(argv), 0)
        self.assertEqual(json.loads(self.output.read_text()), fake_report())
        self.assertEqual(self.call(argv), 2)
        self.assertEqual(calculate.call_count, 1)
        self.assertEqual(self.call([*argv, "--overwrite"]), 0)
        self.assertEqual(calculate.call_count, 2)

    @patch("belgium_kpi.cli.calculate", return_value=fake_report(True))
    def test_require_complete_saves_partial_before_exit_three(self, calculate):
        self.assertEqual(self.call([self.input, "--output", self.output, *PARAMETERS, "--require-complete"]), 3)
        self.assertTrue(self.output.exists())
        self.assertEqual(json.loads(self.output.read_text())["completeness"]["status"], "partial")

    @patch("belgium_kpi.cli.calculate")
    def test_missing_metadata_and_input_overwrite_fail(self, calculate):
        self.assertEqual(self.call([self.input, "--output", self.output]), 2)
        self.assertEqual(self.call([self.input, "--output", self.input, *PARAMETERS, "--overwrite"]), 2)
        self.assertFalse(calculate.called)
        self.assertEqual(self.input.read_bytes(), b"input is mocked by calculation tests")

    def test_batch_isolated_errors_and_relative_paths(self):
        folder = self.root / "batch"
        (folder / "sub").mkdir(parents=True)
        (folder / "good.xlsx").write_bytes(b"good")
        (folder / "sub" / "good.xlsx").write_bytes(b"good nested")
        (folder / "broken.xlsx").write_bytes(b"bad")
        out = self.root / "out"

        def calculate(path, *args, **kwargs):
            if Path(path).name == "broken.xlsx":
                raise ValueError("test broken input")
            return fake_report()

        with patch("belgium_kpi.cli.calculate", side_effect=calculate):
            code = self.call([folder, "--output-dir", out, "--recursive", *PARAMETERS])
        self.assertEqual(code, 2)
        manifest = json.loads((out / "batch_manifest.json").read_text())
        self.assertEqual(manifest["summary"], {"total": 3, "ok": 2, "partial": 0, "errors": 1})
        self.assertTrue((out / "good.json").exists())
        self.assertTrue((out / "sub" / "good.json").exists())

    @patch("belgium_kpi.cli.calculate", return_value=fake_report())
    def test_per_file_config_supplies_metadata_and_overrides_cli(self, calculate):
        config = self.root / "config.json"
        config.write_text(json.dumps({"defaults": {"reporting_date": "2026-09-30", "currency": "EUR", "stock_year": 2026, "amount_unit": "units", "country": "Default"}, "files": {"source.xlsx": {"country": "Belgium"}}}))
        self.assertEqual(self.call([self.input, "--output", self.output, "--batch-config", config, "--country", "CLI default"]), 0)
        self.assertEqual(calculate.call_args.args[1].country, "Belgium")
        self.assertEqual(calculate.call_args.args[1].stock_year, 2026)

    @patch("belgium_kpi.cli.calculate")
    def test_batch_name_collision_is_reported_not_overwritten(self, calculate):
        folder = self.root / "batch"
        folder.mkdir()
        (folder / "same.xlsx").write_bytes(b"one")
        (folder / "same.xlsm").write_bytes(b"two")
        out = self.root / "out"
        self.assertEqual(self.call([folder, "--output-dir", out, *PARAMETERS]), 2)
        manifest = json.loads((out / "batch_manifest.json").read_text())
        self.assertEqual(manifest["summary"]["errors"], 2)
        self.assertFalse(calculate.called)
        self.assertFalse((out / "same.json").exists())

    @patch("belgium_kpi.cli.calculate")
    def test_parameter_file_cannot_be_output(self, calculate):
        manual = self.root / "manual.json"
        manual.write_text('{"KPI_2!G34": 0}')
        self.assertEqual(self.call([self.input, "--output", manual, "--manual-inputs", manual, "--overwrite", *PARAMETERS]), 2)
        self.assertEqual(manual.read_text(), '{"KPI_2!G34": 0}')
        self.assertFalse(calculate.called)

    @patch("belgium_kpi.cli.calculate")
    def test_duplicate_json_keys_are_rejected(self, calculate):
        config = self.root / "config.json"
        config.write_text('{"defaults": {}, "defaults": {}}')
        self.assertEqual(self.call([self.input, "--output", self.output, "--batch-config", config, *PARAMETERS]), 2)
        self.assertFalse(calculate.called)


if __name__ == "__main__":
    unittest.main()
