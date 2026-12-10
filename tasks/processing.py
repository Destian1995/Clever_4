import random


def generate_processing_task(difficulty="medium", *, slot=None):
    width = {"easy": 2, "medium": 4, "hard": 6}[difficulty]
    left = str(random.randint(10 ** (width - 1), 10 ** width - 1))
    pivot = random.randrange(width - 2, width)
    digits = "123456789" if pivot == 0 else "0123456789"
    replacement = random.choice([digit for digit in digits if digit != left[pivot]])
    right = left[:pivot] + replacement + left[pivot + 1:]
    pair = [left, right]
    random.shuffle(pair)
    return "    ".join(pair), "Выбери большее число.", max(pair)


def check_processing_answer(user_answer, correct_answer):
    return user_answer.strip() == correct_answer
