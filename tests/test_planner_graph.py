import unittest

from copilot.planner_graph import trace


class PlannerGraphTests(unittest.TestCase):
    def test_traversal_stops_at_missing_rules_and_handles_cycles(self):
        rules = {"A": ("B", "C"), "B": ("A",), "C": ("D",)}
        result = trace(rules, "A")
        self.assertEqual(result.edges, (("A", "B"), ("A", "C"), ("B", "A"), ("C", "D")))
        self.assertEqual(result.unknown, ("D",))

    def test_a_leaf_with_a_reviewed_rule_is_distinct_from_an_unknown(self):
        self.assertEqual(trace({"A": ()}, "A").unknown, ())
        self.assertEqual(trace({}, "A").unknown, ("A",))
