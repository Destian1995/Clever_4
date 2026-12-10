import random
import sqlite3
import tempfile
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import database
from tasks.mental_math import check_math_answer, generate_task
from tasks.working_memory import check_memory_answer
from utils.adaptive import AdaptiveController
from utils.cognition import (
    ASSESSMENT, PRACTICE, SKILLS, Session, accuracy, next_goal, performance_level, recommended_skill,
)


def finish(mode, count, focus=None):
    session = Session(mode, focus)
    for position in range(session.length):
        task = session.next_task()
        session.submit(task.answer if position < count else None, 1)
    return session


class CognitionTests(unittest.TestCase):
    def test_assessment_is_balanced_and_scored_by_deadline(self):
        session = Session(ASSESSMENT)
        seen = Counter()
        for index in range(session.length):
            task = session.next_task()
            seen[task.skill, task.level] += 1
            if task.skill == "memory":
                self.assertGreater(task.exposure, 0)
            if task.skill == "processing":
                self.assertIn(task.answer, task.options)
                self.assertEqual(len(set(task.options)), 2)
            elapsed = task.seconds if index == 0 else task.seconds - 0.1
            session.submit(task.answer, elapsed)
        self.assertEqual(len(session.answers), 20)
        self.assertEqual(accuracy(session.answers), 95)
        for key in SKILLS:
            self.assertEqual([seen[key, level] for level in ("easy", "medium", "hard")], [1, 2, 1])

    def test_focused_practice_and_adaptation(self):
        session = finish(PRACTICE, 10, "memory")
        memory = [item for item in session.answers if item.skill == "memory"]
        self.assertEqual([item.level for item in memory], ["easy"] * 3 + ["medium"] * 3)
        followup = Session(PRACTICE, "memory", session.answers)
        task = followup.next_task()
        while task.skill != "memory":
            followup.submit(task.answer, 1)
            task = followup.next_task()
        self.assertEqual(task.level, "hard")
        controller = AdaptiveController()
        controller.update("logic", "hard", False)
        controller.update("logic", "hard", False)
        self.assertEqual(controller.get_difficulty_for("logic"), "medium")
        self.assertEqual(controller.get_difficulty_for("memory"), "easy")

    def test_percent_generators_use_exact_integer_math(self):
        rng = random.Random(42)
        with patch("tasks.mental_math.random", rng):
            for level in ("easy", "medium", "hard"):
                for _ in range(120):
                    stimulus, _, answer = generate_task(level, kind="percent")
                    percent, amount = stimulus.split("% от ")
                    self.assertEqual(int(answer) * 100, int(percent) * int(amount))

    def test_numeric_input_accepts_local_decimal_but_scores_exactly(self):
        self.assertTrue(check_math_answer(" −14,50 ", "-14.50"))
        self.assertFalse(check_math_answer("14.501", "14.50"))
        self.assertFalse(check_math_answer("NaN", "14.50"))

    def test_memory_accepts_spacing_and_keeps_digit_order_and_leading_zero(self):
        for entered in ("0927", "0 9 2 7", "09  27", " 0\t927 "):
            self.assertTrue(check_memory_answer(entered, "0927"))
        for entered in ("927", "0279", "0-9-2-7", "09271"):
            self.assertFalse(check_memory_answer(entered, "0927"))

        session = Session(ASSESSMENT)
        first = session.next_task()
        session.submit(first.answer, 1)
        memory = session.next_task()
        self.assertEqual(memory.skill, "memory")
        self.assertTrue(session.submit(" ".join(memory.answer), 1).correct)
        self.assertEqual(session.errors, [])

    def test_performance_levels_cover_every_boundary(self):
        expected = ("Нужно больше практики", "Начальный уровень", "Базовый уровень",
                    "Хороший уровень", "Уверенный уровень")
        for low, high, title in zip((0, 25, 50, 70, 85), (24, 49, 69, 84, 100), expected):
            self.assertEqual(performance_level(low), title)
            self.assertEqual(performance_level(high), title)


class HistoryTests(unittest.TestCase):
    def test_review_persists_error_details_and_keeps_old_summary(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(database, "DB_PATH"):
            path = Path(folder) / "progress.db"
            database.init_db(path, None)
            old_id = database.save_session(finish(ASSESSMENT, 16))
            with closing(sqlite3.connect(path)) as connection, connection:
                connection.execute("DROP TABLE assessment_errors")
            database.init_db(path, None)
            self.assertEqual(database.assessment_history()[0].index, 80)
            self.assertEqual(database.assessment_errors(old_id), [])

            session = Session(ASSESSMENT)
            for position in range(session.length):
                task = session.next_task()
                if position == 0:
                    first_task = task
                    session.submit("0", 1)
                elif position == 1:
                    session.submit(None, task.seconds)
                elif position == 2:
                    session.submit(None, 1)
                else:
                    session.submit(task.answer, 1)
            new_id = database.save_session(session)
            database.init_db(path, None)
            history = database.assessment_history()
            self.assertEqual([(item.session_id, item.index) for item in history], [(old_id, 80), (new_id, 85)])
            errors = database.assessment_errors(new_id)
            self.assertEqual([item.position for item in errors], [0, 1, 2])
            self.assertEqual([item.reason for item in errors], ["wrong", "timeout", "skipped"])
            self.assertEqual([item.response for item in errors], ["0", None, None])
            self.assertEqual(errors[0].stimulus, first_task.stimulus)
            self.assertEqual(errors[0].prompt, first_task.prompt)
            self.assertEqual(errors[0].expected, first_task.answer)
            self.assertTrue(errors[0].tip)
            database.reset_all_scores()
            self.assertEqual(database.assessment_errors(new_id), [])

    def test_complete_history_goals_and_legacy_clear(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(database, "DB_PATH"):
            archive = Path(folder) / "old.db"
            with closing(sqlite3.connect(archive)) as source, source:
                source.execute("CREATE TABLE progress (id, last_test_date, math_score, total_tests)")
                source.execute("INSERT INTO progress VALUES (1, '2025-02-01', 42, 8)")
            path = Path(folder) / "new.db"
            database.init_db(path, archive)
            self.assertEqual(database.legacy_record(), ("2025-02-01", 42, 8))
            self.assertEqual(database.assessment_history(), [])
            with self.assertRaises(ValueError):
                database.save_session(Session(ASSESSMENT))
            database.save_session(finish(ASSESSMENT, 10))
            self.assertEqual(next_goal(database.assessment_history()), 55)
            database.save_session(finish(PRACTICE, 8, "memory"))
            database.save_session(finish(ASSESSMENT, 15))
            database.init_db(path, archive)
            history = database.assessment_history()
            self.assertEqual([item.index for item in history], [50, 75])
            self.assertEqual(next_goal(history), 80)
            count, practice = database.practice_summary()
            self.assertEqual((count, len(practice)), (1, 10))
            self.assertIn(recommended_skill(history, practice), SKILLS)
            database.save_session(finish(ASSESSMENT, 20))
            self.assertEqual(next_goal(database.assessment_history()), 100)
            database.reset_all_scores()
            database.init_db(path, archive)
            self.assertIsNone(database.legacy_record())
            self.assertEqual(database.assessment_history(), [])
            self.assertEqual(database.practice_summary(), (0, []))
