from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from core.fixtures import load_fixture
from core.regulatory import RegulatoryCorpus
from core.storage import WorkspaceStore
from core.validation import ValidationError
from core.workspace import WorkspaceService


ROOT = Path(__file__).resolve().parents[1]
CORPUS = RegulatoryCorpus(ROOT / "data" / "regulatory")


class CoreServiceTests(unittest.TestCase):
    """Use a fresh temporary JSON store for each service behavior test."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorkspaceStore(Path(self.tmp.name) / "organization.json")
        self.service = WorkspaceService(self.store, CORPUS)

    def tearDown(self):
        self.tmp.cleanup()

    def test_corpus_counts_and_relationships(self):
        self.assertEqual(110, len(CORPUS.requirements))
        self.assertEqual(320, len(CORPUS.objectives))
        self.assertEqual(14, len(CORPUS.list_families()))
        self.assertEqual("AC.L2-3.1.1", CORPUS.get_objective("AC.L2-3.1.1[a]")["requirement_id"])

    def test_search_all_families_and_reject_invalid_id(self):
        self.assertTrue(CORPUS.search("multifactor", limit=5))
        with self.assertRaises(ValidationError):
            CORPUS.get_requirement("BAD-ID")
        with self.assertRaises(ValidationError):
            CORPUS.get_objective("3.1.1[a]")

    def test_fixture_load_and_persistence(self):
        fixture = load_fixture("organization_a")
        self.service.reset(fixture)
        reloaded = WorkspaceService(WorkspaceStore(self.store.path), CORPUS).snapshot()
        self.assertEqual(fixture["organization"]["name"], reloaded["organization"]["name"])
        self.assertEqual(len(fixture["evidence"]), len(reloaded["evidence"]))

    def test_validation_duplicate_and_linked_asset_protection(self):
        self.service.reset(load_fixture("organization_a"))
        asset_id = self.service.snapshot()["assets"][0]["asset_id"]
        with self.assertRaises(ValidationError):
            self.service.delete_asset(asset_id)
        evidence = self.service.snapshot()["evidence"][0]
        with self.assertRaises(ValidationError):
            self.service.add_evidence({**evidence, "created_at": None})

    def test_asset_edit_and_evidence_delete_preserve_history(self):
        fixture = load_fixture("organization_a")
        self.service.reset(fixture)
        data = self.service.snapshot()
        asset_id = data["assets"][0]["asset_id"]
        evidence_id = data["evidence"][0]["evidence_id"]
        updated = self.service.edit_asset(asset_id, {"scope_justification": "Updated fictional rationale."})
        self.assertEqual("Updated fictional rationale.", updated["scope_justification"])
        mapping = self.service.add_mapping(evidence_id, "AC.L2-3.1.1", "AC.L2-3.1.1[a]")
        self.service.review_mapping(mapping["mapping_id"], "rejected", "Not relevant in this scenario")
        self.service.delete_evidence(evidence_id)
        after = self.service.snapshot()
        self.assertEqual(len(fixture["evidence"]) - 1, len(after["evidence"]))
        self.assertFalse(any(m["evidence_id"] == evidence_id for m in after["mappings"]))
        self.assertTrue(any(h.get("evidence_id") == evidence_id and h.get("reason") == "evidence_deleted"
                            for h in after["review_history"]))

    def test_invalid_mapping_and_duplicate_pair(self):
        self.service.reset(load_fixture("organization_a"))
        evidence_id = self.service.snapshot()["evidence"][0]["evidence_id"]
        m = self.service.add_mapping(evidence_id, "AC.L2-3.1.1", "AC.L2-3.1.1[a]")
        self.assertEqual("pending", m["review_status"])
        with self.assertRaises(ValidationError):
            self.service.add_mapping(evidence_id, "AC.L2-3.1.1", "AC.L2-3.1.1[a]")
        with self.assertRaises(ValidationError):
            self.service.add_mapping(evidence_id, "AC.L2-3.1.1", "SI.L2-3.14.1[a]")

    def test_edit_invalidates_review_and_recommendation(self):
        self.service.reset(load_fixture("organization_a"))
        data = self.service.snapshot()
        evidence_id = data["evidence"][0]["evidence_id"]
        mapping = self.service.add_mapping(evidence_id, "AC.L2-3.1.1", "AC.L2-3.1.1[a]")
        self.service.review_mapping(mapping["mapping_id"], "accepted", "Human reviewed")
        data = self.service.snapshot()
        data["recommendations"] = [{"evidence_id": evidence_id, "ranked_families": ["AC"]}]
        self.store.save(data)
        self.service.edit_evidence(evidence_id, {"description": "Changed substantive evidence description."})
        result = self.service.snapshot()
        self.assertEqual("pending", result["mappings"][0]["review_status"])
        self.assertEqual([], result["recommendations"])
        self.assertIn("accepted", [entry["previous_status"] for entry in result["review_history"]])

    def test_malformed_workspace_does_not_overwrite_file(self):
        self.store.path.write_text('{broken', encoding='utf-8')
        with self.assertRaises(ValidationError):
            self.store.load()
        self.assertEqual('{broken', self.store.path.read_text(encoding='utf-8'))


if __name__ == "__main__":
    unittest.main()
