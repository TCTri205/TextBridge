from __future__ import annotations

import unittest

from scripts.e7_s6_drill_evidence_invariants import validate


class E7S6DrillEvidenceInvariantTests(unittest.TestCase):
    def test_drill_evidence_artifacts_meet_story_contract(self) -> None:
        self.assertEqual(validate(), [])


if __name__ == "__main__":
    unittest.main()
