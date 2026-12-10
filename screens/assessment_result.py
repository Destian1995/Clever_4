from database import assessment_errors, assessment_history
from screens.components import GOLD, MINT, MUTED, PINK, SKILL_COLORS, Meter, Page, button, card, label, row, stack
from utils.cognition import ASSESSMENT_LENGTH, ASSESSMENT_LEVELS, LEVEL_LABELS, SKILLS, performance_level


ERROR_LABELS = {"wrong": "Неверный ответ", "skipped": "Пропущено", "timeout": "Время вышло"}


class AssessmentResultScreen(Page):
    session_id = None

    def open(self, session_id):
        self.session_id = session_id
        self.go("review")

    def on_pre_enter(self, *_):
        self.assessment = next(
            (run for run in assessment_history() if run.session_id == self.session_id), None
        )
        self.errors = assessment_errors(self.session_id)
        self._show_report()

    def back(self):
        if self.showing_errors:
            self._show_report()
        else:
            self.go("result")

    def _show_report(self):
        self.showing_errors = False
        assessment = self.assessment
        actions = [button("Динамика", lambda: self.go("result"))]
        if self.errors:
            actions.append(button("Разбор ошибок", self._show_errors, True))
        body = self.layout(row(*actions))
        body.add_widget(label("Результат замера", 30, bold=True))
        if assessment is None:
            body.add_widget(label("Результат недоступен.", 16, MUTED))
            return

        correct = round(assessment.index * ASSESSMENT_LENGTH / 100)
        missed = ASSESSMENT_LENGTH - correct
        summary = card(
            label(f"{assessment.index} / 100", 36, MINT, True),
            label(performance_level(assessment.index), 21, bold=True),
            label(f"Верно {correct} из {ASSESSMENT_LENGTH}  ·  {assessment.date:%d.%m.%Y %H:%M}", 15, MUTED),
        )
        if missed and self.errors:
            summary.add_widget(label(f"Ошибки и пропуски: {missed}", 15, GOLD))
        elif missed:
            summary.add_widget(label("Для этого замера сохранилась только сводка.", 15, MUTED))
        else:
            summary.add_widget(label("Все задания решены верно.", 15, MINT))
        body.add_widget(summary)

        per_skill = len(ASSESSMENT_LEVELS)
        profile = card(
            label("Уровни по навыкам", 21, bold=True),
            label(f"По {per_skill} задания на каждый навык в этом замере.", 14, MUTED),
        )
        for (skill, spec), color in zip(SKILLS.items(), SKILL_COLORS):
            score = assessment.scores[skill]
            count = round(score * per_skill / 100)
            skill_row = stack(spacing=4)
            skill_row.add_widget(label(f"{spec.title}  ·  {count} из {per_skill}", 16, color, True))
            skill_row.add_widget(label(performance_level(score), 14, MUTED))
            skill_row.add_widget(Meter(score, color))
            profile.add_widget(skill_row)
        body.add_widget(profile)

    def _show_errors(self):
        self.showing_errors = True
        body = self.layout(row(
            button("К результату", self._show_report),
            button("Динамика", lambda: self.go("result")),
        ))
        body.add_widget(label("Разбор ошибок", 30, bold=True))
        for mistake in self.errors:
            reason = ERROR_LABELS[mistake.reason]
            color = PINK if mistake.reason == "wrong" else GOLD
            body.add_widget(card(
                label(f"Задание {mistake.position + 1}  ·  {SKILLS[mistake.skill].title}", 17, bold=True),
                label(f"{reason}  ·  {LEVEL_LABELS[mistake.level]}", 14, color, True),
                label(mistake.prompt, 16, bold=True),
                label(mistake.stimulus, 20, align="center"),
                label(f"Твой ответ: {mistake.response or '—'}", 16, MUTED),
                label(f"Правильный ответ: {mistake.expected}", 17, MINT, True),
                label(mistake.tip, 15, MUTED),
            ))
