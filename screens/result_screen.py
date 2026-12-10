from kivy.metrics import dp
from kivy.uix.popup import Popup

from database import assessment_history, legacy_record, practice_summary, reset_all_scores
from screens.components import (
    GOLD, MINT, MUTED, PINK, SKILL_COLORS, SURFACE,
    Meter, Page, TrendChart, button, card, label, row, stack,
)
from utils.cognition import PRACTICE, SKILLS, next_goal, performance_level, recommended_skill, skill_scores


class StatsScreen(Page):
    practice_result = None

    def on_pre_enter(self, *_):
        self._build()

    def on_pre_leave(self, *_):
        self.practice_result = None

    def _build(self):
        runs = assessment_history()
        count, practice = practice_summary()
        focus = recommended_skill(runs, practice)
        body = self.layout(row(
            button("Главная", lambda: self.go("menu")),
            button("Новый замер", lambda: self.go("assessment"), True),
        ))
        body.add_widget(label("ЛИЧНАЯ СТАТИСТИКА", 14, MINT, True))
        body.add_widget(label("Динамика", 30, bold=True))

        if self.practice_result:
            self._show_practice(body, self.practice_result)

        if runs:
            self._show_assessment(body, runs, focus)
        else:
            body.add_widget(card(
                label("Начни со стартового замера", 20, bold=True),
                label("Он даст личную точку отсчёта по пяти навыкам. После второго замера здесь появится изменение.",
                      15, MUTED),
            ))

        archived = legacy_record()
        if archived:
            date, points, total = archived
            body.add_widget(card(
                label("Архив устного счёта", 18, bold=True),
                label(f"{date}  ·  {points or 0:g} очков  ·  Всего сессий: {total or 0}", 14, MUTED),
            ))
        if count or runs or archived:
            body.add_widget(button("Очистить историю", self._confirm_clear, danger=True))

    def _show_practice(self, body, session):
        correct = sum(answer.correct for answer in session.answers)
        report = card(
            label("Тренировка завершена", 20, bold=True),
            label(f"{correct} из {session.length} верно", 25, MINT, True),
        )
        for skill, score in skill_scores(session.answers).items():
            if score is not None:
                report.add_widget(label(f"{SKILLS[skill].title}  ·  {score}%", 15, MUTED))
        report.add_widget(button("Ещё тренировка", lambda: self.start(PRACTICE, session.focus)))
        body.add_widget(report)

    def _show_assessment(self, body, runs, focus):
        latest, first = runs[-1], runs[0]
        goal = next_goal(runs)
        recent = runs[-8:]
        summary = card(
            label("Контрольный индекс", 19, bold=True),
            label(f"{latest.index} / 100", 36, MINT, True),
            label(performance_level(latest.index), 16, MINT, True),
            label(f"Старт: {first.index}  ·  Замеров: {len(runs)}", 14, MUTED),
        )
        if len(runs) > 1:
            baseline_delta = latest.index - first.index
            recent_delta = latest.index - runs[-2].index
            summary.add_widget(label(
                f"{baseline_delta:+d} п. от старта  ·  {recent_delta:+d} п. за последний замер",
                15, MINT if baseline_delta >= 0 else PINK, True,
            ))
        if len(runs) >= 6:
            previous_total = sum(run.index for run in runs[-6:-3])
            last_total = sum(run.index for run in runs[-3:])
            change = (last_total - previous_total) / 3
            summary.add_widget(label(f"Последние 3 замера к предыдущим 3: {change:+.1f} п.", 14, MUTED))
        summary.add_widget(TrendChart([run.index for run in recent], goal))
        date_range = f"{recent[0].date:%d.%m.%Y}"
        if recent[0].date.date() != latest.date.date():
            date_range += f" — {latest.date:%d.%m.%Y}"
        summary.add_widget(label(f"{date_range}  ·  Шкала 0–100", 13, MUTED))
        remaining = goal - latest.index
        goal_description = (
            f"До цели ещё {remaining} п." if remaining > 0 else "Удерживай результат на новых примерах."
        )
        summary.add_widget(label(f"Личная цель: {goal}/100. {goal_description}", 15, GOLD, True))
        summary.add_widget(button("Отчёт и разбор ошибок", lambda: self._open_report(latest.session_id)))
        body.add_widget(summary)

        profile = card(label("Результаты по навыкам", 20, bold=True))
        for (skill, spec), color in zip(SKILLS.items(), SKILL_COLORS):
            score = latest.scores[skill]
            delta = f"  ·  {score - first.scores[skill]:+d} п. от старта" if len(runs) > 1 else ""
            profile.add_widget(label(f"{spec.title}  ·  {score}%{delta}", 15, color, True))
            profile.add_widget(label(performance_level(score), 14, MUTED))
            profile.add_widget(Meter(score, color))
        if latest.comparison_time is not None:
            time = f"{latest.comparison_time:.1f}".replace(".", ",")
            profile.add_widget(label(f"Медиана времени верных сравнений: {time} сек.", 13, MUTED))
        body.add_widget(profile)

        if focus:
            body.add_widget(card(
                label("Следующее занятие", 19, bold=True),
                label(f"Фокус: {SKILLS[focus].title.lower()}", 16, GOLD, True),
                label(SKILLS[focus].tip, 15, MUTED),
                button("Тренировать навык", lambda: self.start(PRACTICE, focus)),
            ))
        history = card(label("Последние замеры", 19, bold=True))
        for run in reversed(recent):
            history.add_widget(button(
                f"{run.date:%d.%m.%Y  %H:%M}  ·  {run.index}/100",
                lambda session_id=run.session_id: self._open_report(session_id),
            ))
        body.add_widget(history)

    def _open_report(self, session_id):
        self.manager.get_screen("review").open(session_id)

    def _confirm_clear(self):
        content = stack(padding=12)
        content.add_widget(label("Будут удалены результаты замеров, тренировок и архив устного счёта.", 16))

        def clear():
            reset_all_scores()
            self.practice_result = None
            dialog.dismiss()
            self._build()

        content.add_widget(row(
            button("Отмена", lambda: dialog.dismiss()),
            button("Удалить", clear, danger=True),
        ))
        dialog = Popup(title="Очистить историю?", content=content, size_hint=(0.90, None),
                       height=dp(210), background_color=SURFACE)
        dialog.open()
