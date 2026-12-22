from __future__ import annotations

import unittest

from core.fixtures import load_fixture
from debugger.trace_runner import run_trace
from debugger.viewer import render_viewer


class VisualDebuggerTests(unittest.TestCase):
    def test_trace_records_real_workflow_and_model_recommendation(self):
        trace = run_trace("Admin review record", "account access", "AC.L2-3.1.1[a]")
        statuses = [event["status"] for event in trace["events"]]
        self.assertIn("success", statuses)
        recommendation = next(event for event in trace["events"]
                              if event["title"].startswith("Recommend security families"))
        self.assertEqual("success", recommendation["status"])
        mapping = next(e for e in trace["events"] if e["title"] == "Create pending mapping")
        self.assertEqual("pending", mapping["outputs"]["review_status"])
        snapshot = next(event["outputs"] for event in trace["events"]
                        if event["title"] == "Reload persisted workspace")
        fixture = load_fixture("organization_a")
        # The trace adds one evidence record and one mapping to the seeded fixture.
        self.assertEqual(len(fixture["evidence"]) + 1, len(snapshot["evidence"]))
        self.assertEqual(len(fixture["mappings"]) + 1, len(snapshot["mappings"]))
        self.assertTrue(any(event["title"] == "Calculate deterministic metrics" for event in trace["events"]))
        self.assertTrue(any(event["title"] == "Generate draft readiness PDF" for event in trace["events"]))

    def test_viewer_embeds_trace_as_data(self):
        trace = run_trace("description with <script>", "account", "AC.L2-3.1.1[a]")
        html = render_viewer(trace)
        self.assertIn("CRAI Visual Trace", html)
        self.assertIn("\\u003cscript\\u003e", html)


if __name__ == "__main__":
    unittest.main()
