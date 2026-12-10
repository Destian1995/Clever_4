from dataclasses import dataclass
from statistics import NormalDist


DOMAINS = ("Словесное рассуждение", "Буквенные ряды", "Матрицы", "Пространственное мышление")
MATRIX_PROMPT = "Какой вариант дополняет матрицу?"
ROTATION_PROMPT = "Какой куб можно получить поворотом куба X? D — ни один, H — не знаю."


@dataclass(frozen=True)
class Question:
    code: str
    domain: int
    prompt: str
    options: tuple[str, ...]
    answer: str
    diagram: str = ""


QUESTIONS = (
    Question("VR.04", 0, "Какое число получится, если взять одну пятую от одной четвёртой от одной девятой числа 900?",
             ("2", "3", "4", "5", "6", "7"), "5"),
    Question("VR.16", 0, "Захар выше Матвея, а Роман ниже Захара. Какое утверждение следует из условия?",
             ("Роман выше Матвея", "Роман ниже Матвея", "Они одного роста", "Определить невозможно"),
             "Определить невозможно"),
    Question("VR.17", 0, "Якову 12 лет, а его сестре втрое больше лет. Сколько ей будет, когда Якову исполнится 23 года?",
             ("35", "39", "44", "47", "53", "57"), "47"),
    Question("VR.19", 0, "Послезавтра будет день, который наступает за два дня до четверга. Какой сегодня день?",
             ("Пятница", "Понедельник", "Среда", "Суббота", "Вторник", "Воскресенье"), "Воскресенье"),
    Question("LN.07", 1, "Продолжи ряд латинских букв.\nK  N  P  S  U  ?", tuple("STUVWX"), "X"),
    Question("LN.33", 1, "Продолжи ряд латинских букв.\nV  Q  M  J  H  ?", tuple("EFGHIJ"), "G"),
    Question("LN.34", 1, "Продолжи ряд латинских букв.\nI  J  L  O  S  ?", tuple("TUVXYZ"), "X"),
    Question("LN.58", 1, "Продолжи ряд латинских букв.\nQ  S  N  P  L  ?", tuple("JHINML"), "N"),
    Question("MR.45", 2, MATRIX_PROMPT, tuple("ABCDEF"), "E", "mr45.png"),
    Question("MR.46", 2, MATRIX_PROMPT, tuple("ABCDEF"), "B", "mr46.png"),
    Question("MR.47", 2, MATRIX_PROMPT, tuple("ABCDEF"), "B", "mr47.png"),
    Question("MR.55", 2, MATRIX_PROMPT, tuple("ABCDEF"), "D", "mr55.png"),
    Question("R3D.03", 3, ROTATION_PROMPT, tuple("ABCDEFGH"), "C", "r3d03.png"),
    Question("R3D.04", 3, ROTATION_PROMPT, tuple("ABCDEFGH"), "B", "r3d04.png"),
    Question("R3D.06", 3, ROTATION_PROMPT, tuple("ABCDEFGH"), "F", "r3d06.png"),
    Question("R3D.08", 3, ROTATION_PROMPT, tuple("ABCDEFGH"), "G", "r3d08.png"),
)

# Score frequencies from complete ICAR-16 rows in SAPA, doi:10.7910/DVN/AD9RVY.
# Each tuple counts scores 0 through 16. The published 60+ group (n=32) is too small
# for the reference display. The source groups everyone aged 18 or younger together.
REFERENCE_GROUPS = (
    (18, "18 лет и младше", (7, 28, 55, 69, 88, 96, 84, 102, 105, 88, 89, 82, 67, 51, 37, 28, 18)),
    (24, "19–24 года", (9, 28, 64, 104, 111, 139, 154, 166, 161, 172, 161, 142, 114, 96, 78, 62, 42)),
    (29, "25–29 лет", (4, 8, 20, 31, 26, 41, 36, 46, 49, 48, 47, 58, 48, 38, 18, 28, 22)),
    (34, "30–34 года", (1, 10, 13, 30, 20, 26, 33, 34, 41, 32, 29, 41, 25, 17, 12, 11, 4)),
    (39, "35–39 лет", (1, 4, 12, 15, 16, 21, 24, 20, 16, 15, 20, 14, 11, 12, 11, 6, 4)),
    (49, "40–49 лет", (1, 6, 17, 18, 18, 21, 21, 34, 35, 36, 28, 31, 25, 14, 11, 8, 9)),
    (59, "50–59 лет", (2, 3, 2, 8, 6, 14, 12, 18, 9, 7, 19, 15, 13, 0, 7, 7, 1)),
)


@dataclass(frozen=True)
class ReferenceResult:
    group: str
    sample_size: int
    percentile: float
    approximate_score: int


def parse_age(text):
    value = text.strip()
    if not value.isdecimal() or len(value) > 3:
        return None
    age = int(value)
    return age if 1 <= age <= 120 else None


def age_reference(age, correct):
    if not 0 <= correct <= len(QUESTIONS):
        raise ValueError("Invalid ICAR-16 raw score")
    if not 13 <= age <= 59:
        return None
    _, label, counts = next(group for group in REFERENCE_GROUPS if age <= group[0])
    total = sum(counts)
    # Midrank with a half-observation correction keeps the inverse normal finite.
    rank = (sum(counts[:correct]) + (counts[correct] + 1) / 2) / (total + 1)
    equivalent = 100 + 15 * NormalDist().inv_cdf(rank)
    return ReferenceResult(label, total, rank * 100, 5 * round(equivalent / 5))


class ReasoningTest:
    def __init__(self, age):
        self.age = age
        self.responses = []

    @property
    def current(self):
        position = len(self.responses)
        return QUESTIONS[position] if position < len(QUESTIONS) else None

    def answer(self, question, response):
        if self.current is not question or response not in question.options:
            return False
        self.responses.append(response)
        return True

    def scores(self):
        if self.current is not None:
            raise ValueError("Complete all ICAR-16 questions first")
        totals = [0] * len(DOMAINS)
        for question, selected in zip(QUESTIONS, self.responses):
            totals[question.domain] += selected == question.answer
        return tuple(totals)
