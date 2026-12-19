
"""
AEGIE Phase II - Human Annotation Storage

Stores genuine human interview evaluations separately
from AI-generated concept annotations.

Supports:
- Independent human reviews
- Consensus reviews
- Five validated scoring dimensions
- Duplicate review protection
- Atomic CSV storage
"""

import csv
import os
import tempfile
import threading
import uuid

from datetime import datetime, timezone


class HumanAnnotationStore:

    COLUMNS = [
        "sample_id",
        "annotator_id",
        "review_id",
        "review_type",
        "relevance_score",
        "technical_score",
        "clarity_score",
        "communication_score",
        "overall_score",
        "score_justification",
        "review_status",
        "review_timestamp"
    ]

    SCORE_FIELDS = [
        "relevance_score",
        "technical_score",
        "clarity_score",
        "communication_score",
        "overall_score"
    ]

    VALID_REVIEW_TYPES = {
        "INDEPENDENT",
        "CONSENSUS"
    }

    def __init__(
        self,
        file_path="data/human_annotations.csv"
    ):

        self.file_path = file_path
        self.lock = threading.Lock()

        os.makedirs(
            os.path.dirname(self.file_path) or ".",
            exist_ok=True
        )

        self._initialize_file()

    def _initialize_file(self):

        with self.lock:

            if not os.path.exists(self.file_path):

                self._write_records([])

            else:

                with open(
                    self.file_path,
                    "r",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    reader = csv.DictReader(file)

                    if reader.fieldnames != self.COLUMNS:

                        raise ValueError(
                            "Human annotation CSV schema mismatch. "
                            "Existing file was not modified."
                        )

    def _write_records(self, records):

        directory = (
            os.path.dirname(self.file_path) or "."
        )

        file_descriptor, temp_path = tempfile.mkstemp(
            prefix=".human_annotations_",
            suffix=".tmp",
            dir=directory,
            text=True
        )

        try:

            with os.fdopen(
                file_descriptor,
                "w",
                newline="",
                encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=self.COLUMNS
                )

                writer.writeheader()
                writer.writerows(records)

            os.replace(
                temp_path,
                self.file_path
            )

        except Exception:

            if os.path.exists(temp_path):
                os.remove(temp_path)

            raise

    def save_review(
        self,
        review,
        review_type="INDEPENDENT"
    ):

        if not isinstance(review, dict):

            return {
                "success": False,
                "status": "INVALID_REVIEW"
            }

        sample_id = review.get("sample_id")
        annotator_id = review.get("annotator_id")

        # Validate sample identifier.

        if (
            not isinstance(sample_id, str)
            or not sample_id.strip()
        ):

            return {
                "success": False,
                "status": "SAMPLE_ID_MISSING"
            }

        # Validate annotator identifier.

        if (
            not isinstance(annotator_id, str)
            or not annotator_id.strip()
        ):

            return {
                "success": False,
                "status": "ANNOTATOR_ID_MISSING"
            }

        # Validate review type safely.

        if (
            not isinstance(review_type, str)
            or review_type not in self.VALID_REVIEW_TYPES
        ):

            return {
                "success": False,
                "status": "INVALID_REVIEW_TYPE"
            }

        # Validate all five scoring dimensions.

        for field in self.SCORE_FIELDS:

            value = review.get(field)

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or not 1 <= value <= 5
            ):

                return {
                    "success": False,
                    "status": "INVALID_SCORE",
                    "field": field
                }

        # Validate justification.

        justification = review.get(
            "score_justification"
        )

        if not isinstance(justification, str):

            return {
                "success": False,
                "status": "INVALID_JUSTIFICATION"
            }

        review_id = str(uuid.uuid4())

        timestamp = datetime.now(
            timezone.utc
        ).isoformat()

        new_record = {
            "sample_id": sample_id.strip(),
            "annotator_id": annotator_id.strip(),
            "review_id": review_id,
            "review_type": review_type,

            **{
                field: review[field]
                for field in self.SCORE_FIELDS
            },

            "score_justification": justification,
            "review_status": "COMPLETED",
            "review_timestamp": timestamp
        }

        with self.lock:

            records = []

            if os.path.exists(self.file_path):

                with open(
                    self.file_path,
                    "r",
                    newline="",
                    encoding="utf-8"
                ) as file:

                    records = list(
                        csv.DictReader(file)
                    )

            # Prevent duplicate reviews by the same
            # annotator for the same sample and type.

            for row in records:

                if (
                    row["sample_id"] == sample_id.strip()
                    and row["annotator_id"] == annotator_id.strip()
                    and row["review_type"] == review_type
                ):

                    return {
                        "success": False,
                        "status": "DUPLICATE_REVIEW"
                    }

            records.append(new_record)

            self._write_records(records)

        return {
            "success": True,
            "status": "HUMAN_REVIEW_SAVED",
            "sample_id": sample_id.strip(),
            "review_id": review_id,
            "review_type": review_type,
            "file_path": self.file_path
        }

    def get_reviews(self, sample_id=None):

        with self.lock:

            if not os.path.exists(self.file_path):
                return []

            with open(
                self.file_path,
                "r",
                newline="",
                encoding="utf-8"
            ) as file:

                records = list(
                    csv.DictReader(file)
                )

        if sample_id is not None:

            records = [
                row
                for row in records
                if row["sample_id"] == str(sample_id)
            ]

        return records
