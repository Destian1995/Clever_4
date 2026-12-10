from pathlib import Path
import unittest

from utils.iq_assessment import QUESTIONS, REFERENCE_GROUPS, ReasoningTest, age_reference, parse_age


class ReasoningTestCases(unittest.TestCase):
    def test_age_validation_and_reference_band(self):
        for invalid in ("", "0", "-1", "25.5", "121", "15 лет"):
            self.assertIsNone(parse_age(invalid))
        self.assertEqual(parse_age(" 25 "), 25)
        self.assertIsNone(age_reference(12, 8))
        self.assertEqual(age_reference(13, 8).sample_size, 1094)
        self.assertEqual(age_reference(19, 8).sample_size, 1803)
        self.assertEqual(age_reference(59, 8).sample_size, 143)
        self.assertIsNone(age_reference(60, 8))
        self.assertNotEqual(age_reference(19, 8).percentile, age_reference(35, 8).percentile)

    def test_reference_scoring_extremes_and_distribution(self):
        self.assertEqual(sum(sum(counts) for _, _, counts in REFERENCE_GROUPS), 4542)
        for upper, _, counts in REFERENCE_GROUPS:
            self.assertEqual(len(counts), 17)
            low, high = age_reference(upper, 0), age_reference(upper, 16)
            self.assertTrue(0 < low.percentile < high.percentile < 100)
            self.assertLess(low.approximate_score, high.approximate_score)

    def test_complete_session_and_illustrations(self):
        test = ReasoningTest(24)
        with self.assertRaises(ValueError):
            test.scores()
        folder = Path(__file__).resolve().parents[1] / "assets" / "icar"
        self.assertEqual(len({question.code for question in QUESTIONS}), 16)
        for question in QUESTIONS:
            if question.diagram:
                self.assertTrue((folder / question.diagram).is_file())
            self.assertFalse(test.answer(question, "Недопустимый вариант"))
            self.assertTrue(test.answer(question, question.answer))
            self.assertFalse(test.answer(question, question.answer))
        self.assertEqual(test.scores(), (4, 4, 4, 4))
