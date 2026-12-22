"""Offline tests for restricted agent tools and provider-independent safeguards."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agents.compliance_agent import AgentConfig, build_agent
from agents.logging import ExecutionLogger
from agents.reference_validation import validate_response_references
from agents.tools import ComplianceToolbox, build_tools
from core.fixtures import load_fixture
from core.regulatory import RegulatoryCorpus
from core.storage import WorkspaceStore
from core.validation import ValidationError
from core.workspace import WorkspaceService
from ml.classifier import FamilyRecommender


ROOT = Path(__file__).resolve().parents[1]


class AgentToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.corpus = RegulatoryCorpus(ROOT / "data" / "regulatory")
        self.workspace = WorkspaceService(WorkspaceStore(self.root / "workspace.json"), self.corpus)
        self.workspace.reset(load_fixture("organization_a"))
        self.logger = ExecutionLogger(self.root / "agent.jsonl", model_id="test-model")
        self.recommender = FamilyRecommender(ROOT / "models" / "evidence_classifier.joblib",
                                             ROOT / "models" / "model_metadata.json")
        self.tools = ComplianceToolbox(self.corpus, self.workspace, self.recommender, self.logger)

    def tearDown(self):
        self.temp.cleanup()

    def test_exactly_ten_tools_and_proposal_has_no_review_parameter(self):
        tools = build_tools(self.tools)
        names = {item.name for item in tools}
        self.assertEqual(10, len(names))
        self.assertIn("recommend_families", names)
        self.assertIn("get_readiness_metrics", names)
        proposal = next(item for item in tools if item.name == "propose_mapping")
        self.assertNotIn("review_status", proposal.inputs)

    def test_builds_real_toolcalling_agent_without_making_provider_request(self):
        config = AgentConfig(api_key="test-only-key", model_id="test/local-model")
        agent = build_agent(self.corpus, self.workspace, self.recommender, self.logger, config)
        # smolagents adds its built-in final_answer tool in addition to our ten.
        self.assertEqual(11, len(agent.tools))
        self.assertEqual(10, len(set(agent.tools) - {"final_answer"}))
        self.assertNotIn("python_interpreter", agent.tools)
        self.assertNotIn("terminal", agent.tools)

    def test_family_recommender_uses_registered_evidence_and_reports_advisory_scores(self):
        evidence = self.workspace.snapshot()["evidence"][0]
        result = self.tools.recommend_families(evidence["evidence_id"])
        self.assertTrue(result["available"])
        self.assertLessEqual(len(result["ranked_families"]), 3)
        self.assertIn("uncalibrated", result["warning"])
        self.assertEqual("success", self.logger.events[-1]["tool_status"])

    def test_proposal_is_pending_and_updates_deterministic_metrics(self):
        evidence_id = self.workspace.snapshot()["evidence"][0]["evidence_id"]
        before = self.tools.get_readiness_metrics()
        result = self.tools.propose_mapping(evidence_id, "AC.L2-3.1.1",
                                            "AC.L2-3.1.1[a]", "Account review relevance requires human check.")
        self.assertEqual("pending", result["mapping"]["review_status"])
        self.assertEqual("agent", result["mapping"]["proposed_by"])
        metrics = self.tools.get_readiness_metrics()
        self.assertEqual(before["pending_mapping_count"] + 1, metrics["pending_mapping_count"])
        self.assertEqual(before["accepted_objective_count"], metrics["accepted_objective_count"])
        self.assertEqual(320, metrics["reference_objective_count"])

    def test_invalid_identifiers_duplicate_and_bad_limits_are_rejected_without_mutation(self):
        evidence_id = self.workspace.snapshot()["evidence"][0]["evidence_id"]
        before = self.workspace.snapshot()
        with self.assertRaises(ValidationError):
            self.tools.propose_mapping(evidence_id, "BAD", "BAD[a]", "test")
        self.assertEqual(before, self.workspace.snapshot())
        self.tools.propose_mapping(evidence_id, "AC.L2-3.1.1", "AC.L2-3.1.1[a]", "first")
        after_first = self.workspace.snapshot()
        with self.assertRaises(ValidationError):
            self.tools.propose_mapping(evidence_id, "AC.L2-3.1.1", "AC.L2-3.1.1[a]", "duplicate")
        self.assertEqual(after_first, self.workspace.snapshot())
        with self.assertRaises(ValidationError):
            self.tools.search_requirements("access", limit=1000)

    def test_full_corpus_search_and_unresolved_objectives(self):
        result = self.tools.search_requirements("multifactor", limit=10)
        self.assertEqual("complete 14-family corpus", result["search_scope"])
        unresolved = self.tools.get_unresolved_objectives(family="AC", limit=2)
        self.assertEqual(2, unresolved["count_returned"])
        self.assertIn("not confirmed", unresolved["notice"])

    def test_logger_redacts_credential_like_values(self):
        self.logger.record({"event": "test", "api_key": "secret-value",
                            "user_request": "value sk-or-v1-abcdefghijklmnop Authorization: Bearer abc.def.ghi"})
        lines = self.logger.path.read_text(encoding="utf-8").splitlines()
        record = json.loads(lines[-1])
        self.assertEqual("[REDACTED]", record["api_key"])
        self.assertNotIn("sk-or-v1-abcdefghijklmnop", record["user_request"])
        self.assertNotIn("abc.def.ghi", record["user_request"])

    def test_response_reference_check_validates_ids_but_not_relevance(self):
        evidence_id = self.workspace.snapshot()["evidence"][0]["evidence_id"]
        text = f"Potentially review AC.L2-3.1.1[a] using record {evidence_id}; also examine SI.L2-3.14.9."
        result = validate_response_references(text, self.corpus, self.workspace)
        self.assertEqual(["AC.L2-3.1.1[a]"], result["objectives"])
        self.assertEqual([evidence_id], result["workspace_records"])
        self.assertEqual(["SI.L2-3.14.9"], result["unknown"])
        self.assertIn("does not establish semantic relevance", result["validity_scope"])

    def test_config_requires_explicit_provider_and_valid_bounds(self):
        empty_env = self.root / "empty.env"
        empty_env.write_text("", encoding="utf-8")
        with patch.dict(os.environ, {}, clear=True):
            config = AgentConfig.from_environment(empty_env)
        self.assertFalse(config.configured)
        with patch.dict(os.environ, {"AGENT_MAX_STEPS": "500"}, clear=True):
            with self.assertRaises(ValueError):
                AgentConfig.from_environment(empty_env)


if __name__ == "__main__":
    unittest.main()
