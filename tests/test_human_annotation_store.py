
import csv
import os
import tempfile
import unittest

from src.human_annotation_store import HumanAnnotationStore


class TestHumanAnnotationStore(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

        self.csv_path = os.path.join(
            self.temp_dir.name,
            "human_annotations.csv"
        )

        self.store = HumanAnnotationStore(
            self.csv_path
        )

        self.valid_review = {
            "sample_id": "TEST_001",
            "annotator_id": "REVIEWER_01",
            "relevance_score": 4,
            "technical_score": 5,
            "clarity_score": 4,
            "communication_score": 3,
            "overall_score": 4,
            "score_justification": "Temporary test review."
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_independent_review_is_saved(self):

        result = self.store.save_review(
            self.valid_review
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["status"],
            "HUMAN_REVIEW_SAVED"
        )

        self.assertEqual(
            len(self.store.get_reviews("TEST_001")),
            1
        )

    def test_valid_consensus_review_is_saved(self):

        result = self.store.save_review(
            self.valid_review,
            review_type="CONSENSUS"
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["review_type"],
            "CONSENSUS"
        )

    def test_duplicate_review_is_rejected(self):

        first = self.store.save_review(
            self.valid_review
        )

        second = self.store.save_review(
            self.valid_review
        )

        self.assertTrue(first["success"])
        self.assertFalse(second["success"])

        self.assertEqual(
            second["status"],
            "DUPLICATE_REVIEW"
        )

        self.assertEqual(
            len(self.store.get_reviews("TEST_001")),
            1
        )

    def test_different_reviewers_can_review_same_sample(self):

        first = self.store.save_review(
            self.valid_review
        )

        second_review = self.valid_review.copy()
        second_review["annotator_id"] = "REVIEWER_02"

        second = self.store.save_review(
            second_review
        )

        self.assertTrue(first["success"])
        self.assertTrue(second["success"])

        self.assertEqual(
            len(self.store.get_reviews("TEST_001")),
            2
        )

    def test_invalid_score_is_rejected(self):

        review = self.valid_review.copy()
        review["technical_score"] = 6

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "INVALID_SCORE"
        )

        self.assertEqual(
            len(self.store.get_reviews()),
            0
        )

    def test_boolean_score_is_rejected(self):

        review = self.valid_review.copy()
        review["technical_score"] = True

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "INVALID_SCORE"
        )

    def test_missing_sample_id_is_rejected(self):

        review = self.valid_review.copy()
        review["sample_id"] = ""

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "SAMPLE_ID_MISSING"
        )

    def test_whitespace_sample_id_is_rejected(self):

        review = self.valid_review.copy()
        review["sample_id"] = "   "

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "SAMPLE_ID_MISSING"
        )

    def test_non_string_sample_id_is_rejected(self):

        review = self.valid_review.copy()
        review["sample_id"] = 123

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "SAMPLE_ID_MISSING"
        )

    def test_missing_annotator_id_is_rejected(self):

        review = self.valid_review.copy()
        review["annotator_id"] = ""

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "ANNOTATOR_ID_MISSING"
        )

    def test_whitespace_annotator_id_is_rejected(self):

        review = self.valid_review.copy()
        review["annotator_id"] = "   "

        result = self.store.save_review(review)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "ANNOTATOR_ID_MISSING"
        )

    def test_invalid_review_type_is_rejected(self):

        result = self.store.save_review(
            self.valid_review,
            review_type="INVALID"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "INVALID_REVIEW_TYPE"
        )

    def test_non_string_review_type_is_rejected(self):

        result = self.store.save_review(
            self.valid_review,
            review_type=None
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "INVALID_REVIEW_TYPE"
        )

    def test_invalid_review_object_is_rejected(self):

        result = self.store.save_review(
            "not a dictionary"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "INVALID_REVIEW"
        )

    def test_sample_specific_retrieval(self):

        first = self.valid_review.copy()
        first["sample_id"] = "TEST_A"

        second = self.valid_review.copy()
        second["sample_id"] = "TEST_B"

        self.store.save_review(first)
        self.store.save_review(second)

        self.assertEqual(
            len(self.store.get_reviews("TEST_A")),
            1
        )

        self.assertEqual(
            len(self.store.get_reviews("TEST_B")),
            1
        )

        self.assertEqual(
            len(self.store.get_reviews()),
            2
        )

    def test_csv_schema_is_preserved(self):

        with open(
            self.csv_path,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            self.assertEqual(
                reader.fieldnames,
                HumanAnnotationStore.COLUMNS
            )

    def test_existing_wrong_schema_is_rejected(self):

        wrong_path = os.path.join(
            self.temp_dir.name,
            "wrong_schema.csv"
        )

        with open(
            wrong_path,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)
            writer.writerow([
                "sample_id",
                "incorrect_column"
            ])

        with self.assertRaises(ValueError):

            HumanAnnotationStore(wrong_path)

        with open(
            wrong_path,
            "r",
            encoding="utf-8"
        ) as file:

            content = file.read()

        self.assertEqual(
            content,
            "sample_id,incorrect_column\n"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
