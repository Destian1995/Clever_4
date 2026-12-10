import random


def generate_memory_task(difficulty="medium", *, slot=None):
    length = {"easy": 4, "medium": 5, "hard": 7}[difficulty]
    digits = random.choices("0123456789", k=length)
    reverse = difficulty == "hard" or (
        difficulty == "medium" and (slot == 2 or slot is None and random.randrange(2))
    )
    order = "в обратном порядке" if reverse else "в том же порядке"
    return " ".join(digits), f"Введи цифры {order}.", "".join(digits[::-1] if reverse else digits)


def check_memory_answer(user_answer, correct_answer):
    return "".join(user_answer.split()) == "".join(correct_answer.split())
