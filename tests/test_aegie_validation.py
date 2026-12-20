import csv
import os
import tempfile
import unittest
from unittest.mock import patch

from src.annotation_store import AnnotationStore
from src.agents.evaluation_schema import (
    validate_aegie_scores,
    map_scores_to_dataset,
)
from src.evaluation_feature_store import (
    EXPECTED_FEATURE_KEYS,
    build_feature_record,
    save_evaluation_features,
)
from src.agents.calibrated_scorer import (
    generate_calibrated_scores,
)


class TestAEGIEAnnotationStorage(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = os.path.join(
            self.temp_dir.name,
            "test_annotations.csv"
        )
        self.store = AnnotationStore(self.csv_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_annotation(self, concepts=None):
        if concepts is None:
            concepts = [
                {
                    "concept_number": 1,
                    "expected_concept": "Concept A",
                    "supporting_sentence": "Sentence A",
                    "supporting_sentence_number": 1,
                    "similarity_evidence": 0.8,
                    "annotation_label": "REQUIRES_REVIEW",
                    "explanation": "Test annotation"
                }
            ]

        return {
            "success": True,
            "annotation_source": "AI_GENERATED",
            "sample_id": "TEST001",
            "question_id": "DS_E02",
            "annotation_model": "TEST_MODEL",
            "annotation_timestamp_utc": "2026-12-19T00:00:00Z",
            "concept_annotations": concepts
        }

    def test_valid_ai_annotation_is_saved(self):
        result = self.store.save_annotation(
            self.create_annotation()
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["status"],
            "ANNOTATION_SAVED"
        )

    def test_non_ai_source_is_rejected(self):
        annotation = self.create_annotation()
        annotation["annotation_source"] = "HUMAN"

        result = self.store.save_annotation(annotation)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "INVALID_ANNOTATION_SOURCE"
        )

    def test_duplicate_concepts_in_batch_are_rejected(self):
        annotation = self.create_annotation([
            {
                "concept_number": 1,
                "expected_concept": "Concept A",
                "supporting_sentence": "Sentence A",
                "supporting_sentence_number": 1,
                "similarity_evidence": 0.8,
                "annotation_label": "REQUIRES_REVIEW",
                "explanation": "Test"
            },
            {
                "concept_number": 1,
                "expected_concept": "Concept B",
                "supporting_sentence": "Sentence B",
                "supporting_sentence_number": 2,
                "similarity_evidence": 0.7,
                "annotation_label": "REQUIRES_REVIEW",
                "explanation": "Test"
            }
        ])

        result = self.store.save_annotation(annotation)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "ANNOTATION_ALREADY_EXISTS"
        )

        with open(
            self.csv_path,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:
            records = list(csv.DictReader(file))

        self.assertEqual(len(records), 0)

    def test_existing_annotation_cannot_be_saved_twice(self):
        annotation = self.create_annotation()

        first = self.store.save_annotation(annotation)
        second = self.store.save_annotation(annotation)

        self.assertTrue(first["success"])
        self.assertFalse(second["success"])
        self.assertEqual(
            second["status"],
            "ANNOTATION_ALREADY_EXISTS"
        )

    def test_ai_annotation_does_not_create_human_scores(self):
        result = self.store.save_annotation(
            self.create_annotation()
        )

        self.assertTrue(result["success"])

        with open(
            self.csv_path,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:
            records = list(csv.DictReader(file))

        self.assertEqual(len(records), 1)
        self.assertEqual(
            records[0]["annotation_source"],
            "AI_GENERATED"
        )
        self.assertEqual(
            records[0]["human_review_status"],
            "PENDING"
        )
        self.assertEqual(records[0]["human_score"], "")
        self.assertEqual(records[0]["calibrated_score"], "")


class TestAEGIEScoreValidation(unittest.TestCase):

    def setUp(self):
        self.valid_scores = {
            "relevance_score": 4,
            "technical_score": 5,
            "clarity_score": 4,
            "communication_score": 3,
            "overall_score": 4
        }

    def test_valid_scores_are_accepted(self):
        result = validate_aegie_scores(
            self.valid_scores
        )

        self.assertTrue(result["valid"])

    def test_score_below_range_is_rejected(self):
        scores = self.valid_scores.copy()
        scores["technical_score"] = 0

        result = validate_aegie_scores(scores)

        self.assertFalse(result["valid"])

    def test_score_above_range_is_rejected(self):
        scores = self.valid_scores.copy()
        scores["technical_score"] = 6

        result = validate_aegie_scores(scores)

        self.assertFalse(result["valid"])

    def test_boolean_score_is_rejected(self):
        scores = self.valid_scores.copy()
        scores["technical_score"] = True

        result = validate_aegie_scores(scores)

        self.assertFalse(result["valid"])

    def test_missing_score_is_rejected(self):
        scores = self.valid_scores.copy()
        del scores["technical_score"]

        result = validate_aegie_scores(scores)

        self.assertFalse(result["valid"])

    def test_score_mapping_uses_aegie_columns(self):
        mapped = map_scores_to_dataset(
            self.valid_scores
        )

        self.assertEqual(
            mapped["aegie_relevance_score"], 4
        )
        self.assertEqual(
            mapped["aegie_technical_score"], 5
        )
        self.assertEqual(
            mapped["aegie_overall_score"], 4
        )


class TestAEGIEFeatureStorage(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.feature_path = os.path.join(
            self.temp_dir.name,
            "test_features.csv"
        )

        self.features = {
            key: 0.5
            for key in EXPECTED_FEATURE_KEYS
        }

        self.features.update({
            "participant_id": "TEST_PARTICIPANT",
            "job_role": "Data Scientist",
            "question_id": "DS_E02",
            "difficulty": "Intermediate"
        })

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_feature_record_is_created(self):
        result = build_feature_record(
            sample_id="TEST_FEATURE_001",
            collection_mode="DEVELOPMENT",
            features=self.features
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["status"],
            "FEATURE_RECORD_READY"
        )

    def test_missing_feature_is_rejected(self):
        incomplete_features = self.features.copy()
        incomplete_features.pop(
            next(iter(EXPECTED_FEATURE_KEYS))
        )

        result = build_feature_record(
            sample_id="TEST_FEATURE_002",
            collection_mode="DEVELOPMENT",
            features=incomplete_features
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "FEATURE_KEYS_MISSING"
        )

    def test_duplicate_feature_record_is_not_appended(self):
        with patch(
            "src.evaluation_feature_store.get_feature_path",
            return_value=self.feature_path
        ):
            first = save_evaluation_features(
                sample_id="TEST_FEATURE_003",
                collection_mode="DEVELOPMENT",
                features=self.features
            )

            second = save_evaluation_features(
                sample_id="TEST_FEATURE_003",
                collection_mode="DEVELOPMENT",
                features=self.features
            )

        self.assertTrue(first["success"])
        self.assertEqual(
            first["status"],
            "FEATURE_RECORD_SAVED"
        )
        self.assertTrue(second["success"])
        self.assertEqual(
            second["status"],
            "FEATURE_RECORD_ALREADY_EXISTS"
        )

        with open(
            self.feature_path,
            "r",
            encoding="utf-8"
        ) as file:
            records = list(csv.DictReader(file))

        self.assertEqual(len(records), 1)


class TestAEGIECalibrationProtection(unittest.TestCase):

    @patch(
        "src.agents.calibrated_scorer.calibrated_model_exists",
        return_value=False
    )
    def test_calibration_without_model_is_rejected(
        self,
        mock_model_exists
    ):
        result = generate_calibrated_scores({})

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "CALIBRATION_MODEL_NOT_AVAILABLE"
        )
        self.assertIsNone(result["scores"])


if __name__ == "__main__":
    unittest.main(verbosity=2)