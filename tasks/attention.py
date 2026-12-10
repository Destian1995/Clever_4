import random


def generate_attention_task(difficulty="medium", *, slot=None):
    target, similar = random.choice([
        ("69", "96"), ("37", "73"), ("52", "25"), ("18", "81"),
        ("46", "64"), ("29", "92"), ("57", "75"), ("38", "83"),
    ])
    width, height = {"easy": (4, 3), "medium": (5, 4), "hard": (5, 5)}[difficulty]
    if slot == 2 or slot is None and random.randrange(2):
        distractors = [similar, target[0] * 2, target[1] * 2]
    else:
        distractors = [similar]
    count = random.randint(2, width + 1)
    cells = [target] * count + random.choices(distractors, k=width * height - count)
    random.shuffle(cells)
    grid = "\n".join("   ".join(cells[i:i + width]) for i in range(0, len(cells), width))
    return grid, f"Сколько раз встречается {target}?", str(count)


def check_attention_answer(user_answer, correct_answer):
    return user_answer.strip() == correct_answer
