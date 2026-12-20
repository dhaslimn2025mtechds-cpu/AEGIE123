import unittest

from src.transcript_quality import assess_transcript_quality


class TestTranscriptQuality(unittest.TestCase):

    def test_normal_transcript(self):
        result = assess_transcript_quality(
            "High bias causes underfitting and high variance causes overfitting."
        )
        self.assertFalse(result["review_required"])
        self.assertEqual(result["quality_status"], "NO_HEURISTIC_WARNING")
        self.assertEqual(result["warnings"], [])

    def test_short_transcript(self):
        result = assess_transcript_quality("Overfitting occurs.")
        self.assertTrue(result["review_required"])
        self.assertTrue(any("fewer than four words" in warning
                            for warning in result["warnings"]))

    def test_repeated_words(self):
        result = assess_transcript_quality(
            "the the the the model learns noise and fails"
        )
        self.assertTrue(result["review_required"])
        self.assertTrue(any("repeated" in warning.lower()
                            for warning in result["warnings"]))

    def test_missing_transcript(self):
        result = assess_transcript_quality(None)
        self.assertTrue(result["review_required"])
        self.assertEqual(result["quality_status"], "TRANSCRIPT_MISSING")
        self.assertEqual(result["word_count"], 0)

    def test_invalid_audio_duration(self):
        result = assess_transcript_quality(
            "This is a normal transcript.", "invalid"
        )
        self.assertTrue(any("duration is invalid" in warning.lower()
                            for warning in result["warnings"]))

    def test_valid_audio_duration(self):
        result = assess_transcript_quality(
            "This is a normal transcript.", 2
        )
        self.assertEqual(result["words_per_second"], 2.5)


if __name__ == "__main__":
    unittest.main()
