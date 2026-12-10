from kivy.uix.anchorlayout import AnchorLayout

from database import assessment_history, practice_summary
from screens.components import (
    GOLD, MINT, MUTED, SKILL_COLORS, Meter, Page, ScoreDial, button, card, label, row, stack,
)
from utils.cognition import PRACTICE, SKILLS, next_goal, recommended_skill


class MenuScreen(Page):
    def on_pre_enter(self, *_):
        runs = assessment_history()
        count, practice = practice_summary()
        latest = runs[-1] if runs else None
        focus = recommended_skill(runs, practice)
        body = self.layout(row(
            button("План занятий", lambda: self.go("difficulty")),
            button("Динамика", lambda: self.go("result")),
        ))
        body.add_widget(label("CLEVER 4", 14, MINT, True))
        body.add_widget(label("Когнитивный профиль", 30, bold=True))
        body.add_widget(label("Пять навыков. Личный темп развития.", 16, MUTED))

        dial = ScoreDial(latest.index if latest else None)
        heading = stack(spacing=5)
        heading.add_widget(label("Контрольный индекс", 17, bold=True))
        heading.add_widget(label("Шкала 0–100" if latest else "Первый замер впереди", 15, MUTED))
        heading_slot = AnchorLayout()
        heading_slot.add_widget(heading)
        hero = card(row(heading_slot, dial, height=94))
        if latest:
            target = next_goal(runs)
            change = latest.index - runs[0].index
            delta = f"{change:+d} п. от старта" if len(runs) > 1 else "Стартовый результат"
            hero.add_widget(label(f"{delta}  ·  Цель {target}/100", 14, GOLD, True))
            hero.add_widget(Meter(latest.index / target * 100, GOLD))
        hero.add_widget(button("Повторить замер" if latest else "Начать первый замер",
                               lambda: self.go("assessment"), True))
        body.add_widget(hero)
        body.add_widget(button("IQ-скрининг по возрасту", lambda: self.go("iq")))

        if focus:
            action_title = SKILLS[focus].title
            action_note = "Фокус следующей тренировки по результатам последних замеров."
        else:
            action_title = "Общая тренировка"
            action_note = "Попробуй задания по всем пяти навыкам."
        body.add_widget(card(
            label(action_title, 21, bold=True),
            label(action_note, 14, MUTED),
            button("Тренироваться", lambda: self.start(PRACTICE, focus)),
        ))

        profile = card(label("Навыки", 21, bold=True))
        for (key, skill), color in zip(SKILLS.items(), SKILL_COLORS):
            score = latest.scores[key] if latest else None
            value = "—" if score is None else f"{score}%"
            profile.add_widget(label(f"{skill.title}  ·  {value}", 15, color, True))
            profile.add_widget(Meter(score or 0, color))
        if count:
            profile.add_widget(label(f"Завершено тренировок: {count}", 13, MUTED))
        body.add_widget(profile)
