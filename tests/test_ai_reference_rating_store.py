import os
import tempfile
import unittest

from src.ai_reference_rating_store import AIReferenceRatingStore


class TestAIReferenceRatingStore(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp_dir.name, "ratings.csv")
        self.store = AIReferenceRatingStore(self.path)
        self.rating = {
            "sample_id": "TEST_001",
            "question_id": "DS_E02",
            "job_role": "Data Scientist",
            "annotation_source": "AI_REFERENCE",
            "model_name": "nvidia/nemotron-3.5-super-vl:free",
            "prompt_version": "AI_REFERENCE_V1",
            "rubric_version": "AEGIE_RUBRIC_V1",
            "relevance_score": 5,
            "technical_score": 4,
            "clarity_score": 5,
            "communication_score": 5,
            "overall_score": 5,
            "score_justification": "Relevant and technically correct."
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_rating(self):
        result = self.store.save_rating(self.rating)
        self.assertTrue(result["success"])
        self.assertEqual(len(self.store.get_ratings()), 1)

    def test_duplicate_rating(self):
        self.store.save_rating(self.rating)
        result = self.store.save_rating(self.rating)
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "DUPLICATE_AI_REFERENCE_RATING")

    def test_invalid_score(self):
        rating = self.rating.copy()
        rating["technical_score"] = 6
        result = self.store.save_rating(rating)
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "INVALID_SCORE")

    def test_boolean_score(self):
        rating = self.rating.copy()
        rating["technical_score"] = True
        result = self.store.save_rating(rating)
        self.assertFalse(result["success"])

    def test_invalid_source(self):
        rating = self.rating.copy()
        rating["annotation_source"] = "HUMAN"
        result = self.store.save_rating(rating)
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "INVALID_ANNOTATION_SOURCE")

    def test_missing_sample_id(self):
        rating = self.rating.copy()
        rating["sample_id"] = ""
        result = self.store.save_rating(rating)
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "SAMPLE_ID_MISSING")

    def test_missing_model_metadata(self):
        rating = self.rating.copy()
        rating["model_name"] = ""
        result = self.store.save_rating(rating)
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "INVALID_METADATA")

    def test_missing_justification(self):
        rating = self.rating.copy()
        rating["score_justification"] = ""
        result = self.store.save_rating(rating)
        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "INVALID_JUSTIFICATION")

    def test_sample_filter(self):
        self.store.save_rating(self.rating)
        self.assertEqual(len(self.store.get_ratings("TEST_001")), 1)
        self.assertEqual(len(self.store.get_ratings("UNKNOWN")), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
