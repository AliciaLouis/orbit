
import unittest

from fact_extraction import extract_facts
from importance_scoring import calculate_importance
from classification import classify_fact
from duplicate_detection import is_duplicate
from decision_engine import process_input


class TestMemoryIntelligence(unittest.TestCase):

    def test_fact_extraction(self):
        facts = extract_facts(
            "We decided to use Flask. I like blue."
        )
        self.assertEqual(len(facts), 1)

    def test_importance_scoring(self):
        score = calculate_importance(
            "We decided to use Flask"
        )
        self.assertGreaterEqual(score, 6)

    def test_classification(self):
        category = classify_fact(
            "We decided to use Flask"
        )
        self.assertEqual(category, "decision")

    def test_duplicate_detection(self):
        result = is_duplicate(
            "We decided to use Flask!",
            ["We decided to use Flask."]
        )
        self.assertTrue(result)

    def test_decision_engine(self):
        results = process_input(
            "We decided to use Flask."
        )
        self.assertEqual(results[0]["decision"], "STORE")


if __name__ == "__main__":
    unittest.main()
