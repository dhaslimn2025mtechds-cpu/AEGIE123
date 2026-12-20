"""
AEGIE Phase II - AI Reference Rating Manager

Generates explicitly labelled AI-reference pseudo-ratings.
These ratings are not human-validated ground truth.
"""

import json
import os
import urllib.error
import urllib.request

from src.ai_reference_rating_store import AIReferenceRatingStore
from src.agents.evaluation_rubric import get_evaluation_rubric
from src.agents.reference_registry import get_reference_answer


class AIReferenceRatingManager:
    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    MODEL_NAME = "nvidia/nemotron-3.5-super-vl:free"
    PROMPT_VERSION = "AI_REFERENCE_PROMPT_V1"
    RUBRIC_VERSION = "AEGIE_RUBRIC_V1"

    SCORE_FIELDS = (
        "relevance_score",
        "technical_score",
        "clarity_score",
        "communication_score",
        "overall_score",
    )

    def __init__(self, api_key=None, store=None, model_name=None, timeout=60):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.store = store or AIReferenceRatingStore()
        self.model_name = model_name or self.MODEL_NAME
        self.timeout = timeout

    def _build_prompt(self, row, reference):
        rubric = get_evaluation_rubric()
        payload = {
            "job_role": row["job_role"],
            "question_id": row["question_id"],
            "question": reference["question"],
            "candidate_transcript": row["transcript"],
            "reference_answer": reference["reference_answer"],
            "key_concepts": reference["key_concepts"],
            "acceptable_examples": reference["acceptable_examples"],
            "rating_rubric": rubric,
        }
        instructions = """
Evaluate the candidate transcript as an interview response using the supplied
question-specific reference material and the exact five-dimensional rubric.

Scoring rules:
- Score relevance, technical correctness, clarity, communication, and overall
  independently, each as an integer from 1 to 5.
- Judge technical correctness against the underlying concepts, not exact wording.
- Accept technically valid alternative explanations and examples.
- Do not require every reference phrase to appear verbatim.
- Do not infer technical correctness from semantic similarity.
- Do not penalize minor speech-recognition transcription errors unless meaning
  is genuinely unclear.
- Clarity concerns organization and understandability.
- Communication concerns interview-appropriate expression and delivery as
  represented in the transcript; do not infer voice qualities that are absent.
- Overall should reflect the response as a whole, not simply copy another score.
- Give a concise evidence-based justification.
- These are AI-generated reference ratings (pseudo-labels), not human ratings
  or independently validated ground truth.

Return only one valid JSON object with exactly these keys:
relevance_score, technical_score, clarity_score, communication_score,
overall_score, justification.

All five scores must be integers from 1 through 5. The justification must be
a non-empty string. Do not include markdown fences or extra text.
"""
        return instructions + "\n\nINPUT:\n" + json.dumps(
            payload, ensure_ascii=False, indent=2
        )

    def _validate_row(self, row):
        if not isinstance(row, dict):
            return None, {"success": False, "status": "INVALID_ROW"}

        required = ("sample_id", "question_id", "job_role", "transcript")
        for field in required:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                return None, {
                    "success": False,
                    "status": "MISSING_REQUIRED_FIELD",
                    "field": field,
                }

        reference = get_reference_answer(row["question_id"].strip())
        if reference is None:
            return None, {
                "success": False,
                "status": "REFERENCE_NOT_FOUND",
                "question_id": row["question_id"],
            }

        if reference.get("job_role") != row["job_role"].strip():
            return None, {
                "success": False,
                "status": "REFERENCE_ROLE_MISMATCH",
                "question_id": row["question_id"],
            }

        return reference, None

    def _request_rating(self, prompt):
        if not self.api_key:
            return None, {
                "success": False,
                "status": "API_KEY_MISSING",
            }

        body = {
            "model": self.model_name,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a careful interview-response evaluator. Follow the requested JSON schema exactly.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": 0,
            "max_tokens": 700,
            "reasoning": {"enabled": False},
        }

        request = urllib.request.Request(
            self.API_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self.api_key,
                "Content-Type": "application/json",
                "HTTP-Referer": "https://localhost/aegie",
                "X-Title": "AEGIE Phase II AI Reference Rating",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                response_data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:1000]
            except Exception:
                detail = ""
            return None, {
                "success": False,
                "status": "OPENROUTER_HTTP_ERROR",
                "http_status": exc.code,
                "detail": detail,
            }
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return None, {
                "success": False,
                "status": "OPENROUTER_CONNECTION_ERROR",
                "detail": str(exc)[:500],
            }
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None, {
                "success": False,
                "status": "INVALID_API_RESPONSE",
            }

        try:
            choice = response_data["choices"][0]
            finish_reason = choice.get("finish_reason")
            content = choice["message"].get("content")
        except (KeyError, IndexError, TypeError):
            return None, {
                "success": False,
                "status": "API_RESPONSE_SCHEMA_ERROR",
            }

        if finish_reason != "stop":
            return None, {
                "success": False,
                "status": "INCOMPLETE_MODEL_RESPONSE",
                "finish_reason": finish_reason,
            }

        if not isinstance(content, str) or not content.strip():
            return None, {
                "success": False,
                "status": "EMPTY_MODEL_RESPONSE",
            }

        try:
            rating = json.loads(content.strip())
        except json.JSONDecodeError:
            return None, {
                "success": False,
                "status": "MODEL_OUTPUT_NOT_VALID_JSON",
                "output_preview": content[:300],
            }

        if not isinstance(rating, dict):
            return None, {
                "success": False,
                "status": "MODEL_OUTPUT_NOT_OBJECT",
            }

        expected_keys = set(self.SCORE_FIELDS) | {"justification"}
        if set(rating.keys()) != expected_keys:
            return None, {
                "success": False,
                "status": "MODEL_OUTPUT_SCHEMA_MISMATCH",
            }

        for field in self.SCORE_FIELDS:
            value = rating.get(field)
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 5:
                return None, {
                    "success": False,
                    "status": "INVALID_MODEL_SCORE",
                    "field": field,
                }

        justification = rating.get("justification")
        if not isinstance(justification, str) or not justification.strip():
            return None, {
                "success": False,
                "status": "MODEL_JUSTIFICATION_MISSING",
            }

        return rating, None

    def rate_one(self, row):
        reference, error = self._validate_row(row)
        if error:
            return error

        prompt = self._build_prompt(row, reference)
        rating, error = self._request_rating(prompt)
        if error:
            return error

        record = {
            "sample_id": row["sample_id"].strip(),
            "question_id": row["question_id"].strip(),
            "job_role": row["job_role"].strip(),
            "annotation_source": "AI_REFERENCE",
            "model_name": self.model_name,
            "prompt_version": self.PROMPT_VERSION,
            "rubric_version": self.RUBRIC_VERSION,
            "relevance_score": rating["relevance_score"],
            "technical_score": rating["technical_score"],
            "clarity_score": rating["clarity_score"],
            "communication_score": rating["communication_score"],
            "overall_score": rating["overall_score"],
            "score_justification": rating["justification"].strip(),
        }

        return self.store.save_rating(record)
