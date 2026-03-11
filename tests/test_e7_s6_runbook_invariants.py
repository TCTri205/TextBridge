from __future__ import annotations

import unittest

from scripts.e7_s6_runbook_invariants import validate


class E7S6RunbookInvariantTests(unittest.TestCase):
    def test_runbook_pack_and_template_meet_story_contract(self) -> None:
        self.assertEqual(validate(), [])


if __name__ == "__main__":
    unittest.main()
