import random


def generate_logic_task(difficulty="medium", *, slot=None):
    start = random.randint(2, 15)
    step = random.randint(2, 8)
    if difficulty == "easy":
        values = [start + i * step for i in range(6)]
    elif difficulty == "medium" and (slot == 1 or slot is None and random.randrange(2)):
        values = [start + i * step + i * (i - 1) // 2 for i in range(6)]
    elif difficulty == "medium":
        second_step = step + random.randint(1, 4)
        values = [start + (i // 2) * (step + second_step) + (i % 2) * step for i in range(6)]
    else:
        factor = random.randint(2, 3)
        values = [start]
        for i in range(5):
            values.append(values[-1] * factor if i % 2 == 0 else values[-1] + step)
    return "  ".join(map(str, values[:-1])) + "  ?", "Продолжи закономерность.", str(values[-1])


def check_logic_answer(user_answer, correct_answer):
    return user_answer.strip() == correct_answer
