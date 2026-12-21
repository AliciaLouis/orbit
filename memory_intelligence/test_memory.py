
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


    def test_similar_duplicate_detection(self):
        from duplicate_detection import is_duplicate

        result = is_duplicate(
            "We decided to use Flask",
            ["We have chosen Flask for our project"]
        )

        self.assertTrue(result)

    def test_different_memory(self):
        from duplicate_detection import is_duplicate

        result = is_duplicate(
            "We decided to use Flask",
            ["Our project deadline is January 15"]
        )

        self.assertFalse(result)

    
    def test_uncertainty_detection(self):
        from uncertainty_detection import detect_uncertainty

        self.assertTrue(
            detect_uncertainty("I think we should use Flask")
        )

        self.assertFalse(
            detect_uncertainty("We decided to use Flask")
        )

    def test_confidence_scoring(self):
        from uncertainty_detection import calculate_confidence

        self.assertGreater(
            calculate_confidence("We decided to use Flask"),
            calculate_confidence("Maybe we should use Flask")
        )

    def test_uncertain_fact_requires_confirmation(self):
        results = process_input(
            "We decided to use Flask. Maybe we should use Django."
        )

        self.assertEqual(results[1]["decision"], "ASK")

    def test_contradiction_update(self):
        results = process_input(
            "We decided to use Django.",
            ["We decided to use Flask."]
        )

        self.assertEqual(results[0]["decision"], "UPDATE")

    
    def test_source_tracking(self):
        results = process_input(
            "We decided to use Flask.",
            source="team_discussion"
        )

        self.assertEqual(
            results[0]["source"],
            "team_discussion"
        )

    def test_timestamp_tracking(self):
        results = process_input(
            "We decided to use Flask."
        )

        self.assertIn("timestamp", results[0])
        self.assertTrue(results[0]["timestamp"])

    def test_empty_input(self):
        results = process_input("")

        self.assertEqual(results, [])

    
    # Test 15: Multiple facts in one conversation
    def test_multiple_facts(self):
        results = process_input(
            "We decided to use Flask. The project deadline is January 15."
        )

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["category"], "decision")
        self.assertEqual(results[1]["category"], "deadline")

    # Test 16: Same decision expressed using different wording
    def test_semantically_similar_duplicate(self):
        result = is_duplicate(
            "We decided to use Flask",
            ["We have chosen Flask for our project"]
        )

        self.assertTrue(result)

    # Test 17: Contradictory deadlines
    def test_contradictory_deadlines(self):
        results = process_input(
            "The project deadline is February 1.",
            ["The project deadline is January 15."]
        )

        self.assertEqual(results[0]["decision"], "UPDATE")
        self.assertIsNotNone(results[0]["contradicts"])

    # Test 18: Uncertain information conflicting with an existing memory
    def test_uncertain_conflicting_information(self):
        results = process_input(
            "Maybe we should use Django.",
            ["We decided to use Flask."]
        )

        self.assertEqual(results[0]["decision"], "ASK")

    # Test 19: Irrelevant information
    def test_irrelevant_information(self):
        results = process_input(
            "I like blue. The weather is nice today."
        )

        self.assertEqual(results, [])

    # Test 20: Repeated facts in the same input
    def test_repeated_facts_in_same_input(self):
        results = process_input(
            "We decided to use Flask. We decided to use Flask."
        )

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["decision"], "STORE")
        self.assertEqual(results[1]["decision"], "SKIP")


if __name__ == "__main__":
    unittest.main()
