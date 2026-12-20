from __future__ import annotations

import csv
import io
import json
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

from analytics.readiness import calculate_readiness
from analytics.visualization import save_family_coverage_chart
from core.regulatory import RegulatoryCorpus
from reporting.evidence_matrix import build_evidence_matrix
from reporting.readiness_report import build_readiness_pdf
from reporting.ssp_generator import build_ssp_docx


ROOT = Path(__file__).resolve().parents[1]
CORPUS = RegulatoryCorpus(ROOT / "data" / "regulatory")
FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "readiness_metrics_workspace.json").read_text(encoding="utf-8"))


class AnalyticsReportingTests(unittest.TestCase):
    def test_statistical_fixture_exact_expectations(self):
        result = calculate_readiness(FIXTURE, CORPUS.tables["assessment_objectives"], as_of=date(2026, 12, 17))
        self.assertEqual(5, result["registered_evidence_count"])
        self.assertEqual(3, result["accepted_mapping_count"])
        self.assertEqual(1, result["pending_mapping_count"])
        self.assertEqual(1, result["rejected_mapping_count"])
        self.assertEqual(2, result["accepted_objective_count"])
        self.assertEqual(318, result["objectives_without_accepted_evidence_count"])
        self.assertAlmostEqual(0.625, result["reviewed_evidence_coverage_percent"])
        self.assertAlmostEqual(0.3125, result["candidate_evidence_coverage_percent"])
        self.assertAlmostEqual(0.25, result["mapping_rejection_rate"])

    def test_empty_workspace_metrics(self):
        result = calculate_readiness({}, CORPUS.tables["assessment_objectives"], as_of=date(2026, 12, 17))
        self.assertEqual(0.0, result["reviewed_evidence_coverage_percent"])
        self.assertEqual(320, result["objectives_without_accepted_evidence_count"])
        self.assertIsNone(result["mapping_rejection_rate"])
        self.assertEqual([], result["unmapped_evidence_ids"])

    def test_matrix_includes_all_unmapped_objectives(self):
        rows = list(csv.DictReader(io.StringIO(build_evidence_matrix(FIXTURE, CORPUS))))
        self.assertEqual(321, len(rows))  # 320 objectives, with one extra row for the duplicate objective link
        self.assertEqual(316, sum(row["review_status"] == "unmapped" for row in rows))

    def test_reports_and_chart_generate(self):
        metrics = calculate_readiness(FIXTURE, CORPUS.tables["assessment_objectives"], as_of=date(2026, 12, 17))
        pdf = build_readiness_pdf(FIXTURE, metrics, generated_on=date(2026, 12, 17))
        docx = build_ssp_docx(FIXTURE, CORPUS, ["AC.L2-3.1.1"])
        self.assertTrue(pdf.startswith(b"%PDF-"))
        with zipfile.ZipFile(io.BytesIO(docx)) as archive:
            self.assertIn("word/document.xml", archive.namelist())
            body = archive.read("word/document.xml").decode("utf-8")
            self.assertIn("AC.L2-3.1.1[a]", body)
            self.assertIn("does not establish", body)
        with tempfile.TemporaryDirectory() as temp:
            chart = save_family_coverage_chart(metrics, Path(temp) / "coverage.png")
            self.assertGreater(chart.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
