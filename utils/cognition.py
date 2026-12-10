from dataclasses import dataclass
from random import choice, sample, shuffle
from statistics import median

from tasks.attention import check_attention_answer, generate_attention_task
from tasks.logic import check_logic_answer, generate_logic_task
from tasks.mental_math import check_math_answer, generate_task
from tasks.processing import check_processing_answer, generate_processing_task
from tasks.working_memory import check_memory_answer, generate_memory_task
from utils.adaptive import LEVELS, AdaptiveController


ASSESSMENT = "assessment"
PRACTICE = "practice"
PROTOCOL = 1
LEVEL_LABELS = dict(zip(LEVELS, ("Базовый", "Средний", "Продвинутый")))
ASSESSMENT_LEVELS = ("easy", "medium", "medium", "hard")
PRACTICE_LENGTH = 10


@dataclass(frozen=True)
class Skill:
    title: str
    generator: object
    checker: object
    tip: str
    limits: tuple[int, int, int]


SKILLS = {
    "logic": Skill("Логика", generate_logic_task, check_logic_answer,
                   "Сравни соседние числа. Проверь правило на всей последовательности.", (35, 45, 55)),
    "memory": Skill("Рабочая память", generate_memory_task, check_memory_answer,
                    "Разбей цифры на группы по две или три и мысленно повтори их.", (20, 25, 30)),
    "attention": Skill("Внимание", generate_attention_task, check_attention_answer,
                       "Проверяй символы слева направо по одной строке.", (20, 25, 30)),
    "processing": Skill("Скорость сравнения", generate_processing_task, check_processing_answer,
                        "Сравнивай числа слева направо до первой различающейся цифры.", (5, 5, 5)),
    "math": Skill("Устный счёт", generate_task, check_math_answer,
                  "Считай по шагам и проверяй порядок действий.", (45, 60, 75)),
}
ASSESSMENT_LENGTH = len(SKILLS) * len(ASSESSMENT_LEVELS)


@dataclass(frozen=True)
class Task:
    skill: str
    level: str
    stimulus: str
    prompt: str
    answer: str
    seconds: int
    exposure: int = 0
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class Answer:
    skill: str
    level: str
    correct: bool
    elapsed: float


@dataclass(frozen=True)
class AssessmentError:
    position: int
    skill: str
    level: str
    reason: str
    stimulus: str
    prompt: str
    expected: str
    response: str | None
    tip: str


def make_task(skill, level, slot=None):
    spec = SKILLS[skill]
    rank = LEVELS.index(level)
    exposure = 0
    options = ()
    if skill == "math":
        kind = ("arith", "percent", "missing", "power")[slot] if slot is not None else None
        stimulus, prompt, answer = spec.generator(level, kind=kind)
    else:
        stimulus, prompt, answer = spec.generator(level, slot=slot)
    if skill == "memory":
        exposure = (4, 6, 8)[rank]
    if skill == "processing":
        options = tuple(stimulus.split("    "))
    return Task(skill, level, stimulus, prompt, answer, spec.limits[rank], exposure, options)


class Session:
    def __init__(self, mode, focus=None, practice_history=()):
        self.mode = mode
        self.focus = focus
        self.answers = []
        self.errors = []
        self._seen = set()
        self._plan = []
        self._adaptive = AdaptiveController()
        if mode == ASSESSMENT:
            self._plan = [(skill, level, slot)
                          for slot, level in enumerate(ASSESSMENT_LEVELS) for skill in SKILLS]
        elif mode == PRACTICE:
            for answer in practice_history:
                self._adaptive.update(answer.skill, answer.level, answer.correct)
            for _ in range(2):
                block = list(SKILLS) if focus is None else [focus] * 3 + sample(
                    [skill for skill in SKILLS if skill != focus], 2
                )
                shuffle(block)
                self._plan.extend((skill, None, None) for skill in block)
        else:
            raise ValueError(f"Unknown session mode: {mode}")
        self.task = None

    @property
    def length(self):
        return len(self._plan)

    def next_task(self):
        if self.task is not None or len(self.answers) == self.length:
            return self.task
        skill, level, slot = self._plan[len(self.answers)]
        level = level or self._adaptive.get_difficulty_for(skill)
        for _ in range(20):
            task = make_task(skill, level, slot)
            key = (skill, task.stimulus, task.prompt)
            if key not in self._seen:
                break
        self._seen.add(key)
        self.task = task
        return task

    def submit(self, response, elapsed):
        if self.task is None:
            raise RuntimeError("No task is awaiting an answer")
        task = self.task
        within_limit = 0 <= elapsed < task.seconds
        correct = (response is not None and within_limit
                   and SKILLS[task.skill].checker(response, task.answer))
        if self.mode == ASSESSMENT and not correct:
            reason = "timeout" if not within_limit else "skipped" if response is None else "wrong"
            self.errors.append(AssessmentError(
                len(self.answers), task.skill, task.level, reason, task.stimulus, task.prompt,
                task.answer, response.strip() if response is not None else None, explanation(task),
            ))
        answer = Answer(task.skill, task.level, correct, min(task.seconds, max(0, elapsed)))
        self.answers.append(answer)
        if self.mode == PRACTICE:
            self._adaptive.update(answer.skill, answer.level, answer.correct)
        self.task = None
        return answer

    def discard_task(self):
        self.task = None


def accuracy(answers):
    return round(100 * sum(answer.correct for answer in answers) / len(answers)) if answers else None


def skill_scores(answers):
    return {skill: accuracy([item for item in answers if item.skill == skill]) for skill in SKILLS}


def performance_level(score):
    for threshold, title in (
        (85, "Уверенный уровень"),
        (70, "Хороший уровень"),
        (50, "Базовый уровень"),
        (25, "Начальный уровень"),
    ):
        if score >= threshold:
            return title
    return "Нужно больше практики"


def processing_time(answers):
    times = [item.elapsed for item in answers if item.skill == "processing" and item.correct]
    return median(times) if times else None


def explanation(task):
    if task.skill == "logic":
        values = [int(value) for value in task.stimulus.split()[:-1]]
        first, second = values[1] - values[0], values[2] - values[1]
        if task.level == "easy":
            return f"К каждому числу прибавляй {first}."
        if task.level == "hard":
            return f"Чередуй умножение на {values[1] // values[0]} и прибавление {second}."
        if values[3] - values[2] == first:
            return f"Чередуй прибавление {first} и {second}."
        return "Прибавляй на единицу больше, чем на предыдущем шаге."
    if task.skill == "math":
        for marker, tip in (
            ("%", "Найди один процент: раздели число на 100. Умножь результат на нужный процент."),
            ("___", "Выполни обратные действия, чтобы оставить пропуск по одну сторону равенства."),
            ("√", "Подбери число, квадрат которого равен числу под корнем."),
            ("^", "Запиши произведение одинаковых множителей. Их количество равно показателю степени."),
        ):
            if marker in task.stimulus:
                return tip
    return SKILLS[task.skill].tip


def recommended_skill(assessments, recent_practice=()):
    if not assessments:
        return None
    recent = assessments[-3:]
    weakest = min(
        SKILLS,
        key=lambda skill: sum(run.scores[skill] for run in recent),
    )
    minimum = sum(run.scores[weakest] for run in recent)
    tied = [skill for skill in SKILLS if sum(run.scores[skill] for run in recent) == minimum]
    return min(tied, key=lambda skill: sum(item.skill == skill for item in recent_practice))


def next_goal(assessments):
    if not assessments:
        return None
    target = min(100, assessments[0].index + 5)
    for run in assessments[1:]:
        if run.index >= target:
            target = min(100, (run.index // 5 + 1) * 5)
    return target
