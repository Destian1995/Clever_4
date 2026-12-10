from database import assessment_history, practice_summary
from screens.components import MINT, MUTED, GOLD, Page, button, card, label, row
from utils.cognition import (
    ASSESSMENT, ASSESSMENT_LENGTH, PRACTICE, PRACTICE_LENGTH, SKILLS, recommended_skill,
)


class AssessmentScreen(Page):
    def on_pre_enter(self, *_):
        body = self.layout(row(
            button("Главная", lambda: self.go("menu")),
            button("Начать замер", lambda: self.start(ASSESSMENT), True),
        ))
        body.add_widget(label("КОНТРОЛЬНЫЙ ЗАМЕР", 14, MINT, True))
        body.add_widget(label("Проверь свой уровень", 30, bold=True))
        body.add_widget(card(
            label(f"{ASSESSMENT_LENGTH} заданий", 22, bold=True),
            label("Логика, рабочая память, внимание, скорость сравнения и устный счёт.", 16, MUTED),
            label("На каждое задание отведено время. В задачах на память цифры исчезнут до ввода ответа.", 15),
        ))
        body.add_widget(card(
            label("Как считаются баллы", 20, bold=True),
            label("Каждый верный ответ даёт 5 баллов из 100. В следующих замерах изменятся примеры, "
                  "а порядок, типы заданий, уровни и лимиты времени сохранятся.", 15, MUTED),
            label("Индекс показывает результат на заданиях Clever 4. Для оценки IQ нужен "
                  "стандартизированный тест с возрастными нормами.", 15, GOLD),
        ))


class DifficultyScreen(Page):
    def on_pre_enter(self, *_):
        _, recent = practice_summary()
        focus = recommended_skill(assessment_history(), recent)
        body = self.layout(row(button("Главная", lambda: self.go("menu"))))
        body.add_widget(label("ТРЕНИРОВКА", 14, MINT, True))
        body.add_widget(label("План занятий", 30, bold=True))
        body.add_widget(label(
            f"{PRACTICE_LENGTH} заданий с разбором. Три верных ответа подряд повышают сложность навыка. "
            "Две ошибки подряд снижают её.", 16, MUTED,
        ))
        if focus:
            body.add_widget(card(
                label("Рекомендованный фокус", 14, GOLD, True),
                label(SKILLS[focus].title, 22, bold=True),
                label("Шесть заданий на выбранный навык и четыре на другие.", 15, MUTED),
                button("Начать тренировку", lambda: self.start(PRACTICE, focus), True),
            ))
        body.add_widget(button("Все навыки поровну", lambda: self.start(PRACTICE), not focus))
        body.add_widget(label("Выбрать фокус", 19, bold=True))
        for key, skill in SKILLS.items():
            body.add_widget(button(skill.title, lambda selected=key: self.start(PRACTICE, selected)))
