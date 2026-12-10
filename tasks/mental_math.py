import random
import math
import operator
from decimal import Decimal, InvalidOperation
from fractions import Fraction


OPERATIONS = {
    '+': operator.add,
    '-': operator.sub,
    '*': operator.mul,
    '/': operator.truediv,
}


def _format_answer(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


# ─── TASK GENERATORS ────────────────────────────────────────────────────────

def _gen_arith(difficulty):
    if difficulty == 'easy':
        a = random.randint(5, 50)
        b = random.randint(2, 30)
        op = random.choice(['+', '-', '*', '/'])
        if op == '/':
            r = random.randint(1, 15)
            b = random.randint(1, 15)
            a = r * b
        result = OPERATIONS[op](a, b)
        return f"{a} {op} {b}", result

    elif difficulty == 'medium':
        for _ in range(500):
            num_ops = random.choice([2, 3])
            if num_ops == 2:
                ops = random.choices(['+', '-', '*', '/'], k=2)
                a = random.randint(3, 15) if ops[0] in ['*', '/'] else random.randint(50, 200)
                b = random.randint(3, 15) if ops[0] in ['*', '/'] else random.randint(10, 60)
                c = random.randint(10, 50) if ops[1] in ['*', '/'] else random.randint(1, 100)
                expr = f"({a}{ops[0]}{b}){ops[1]}{c}"
            else:
                ops = random.choices(['+', '-', '*', '/'], k=3)
                if ops[0] in ['*', '/'] and ops[1] in ['*', '/']:
                    continue
                a, b, c, d = (random.randint(5, 25) for _ in range(4))
                expr = f"(({a}{ops[0]}{b}){ops[1]}{c}){ops[2]}{d}"
            val = OPERATIONS[ops[0]](Fraction(a), b)
            val = OPERATIONS[ops[1]](val, c)
            if num_ops == 3:
                val = OPERATIONS[ops[2]](val, d)
            if abs(val * 2 - round(val * 2)) < 1e-9 and -10000 < val < 10000:
                return expr, float(val)
        # fallback
        a, b = random.randint(20, 99), random.randint(5, 30)
        return f"{a}*{b}", a * b

    else:  # hard
        for _ in range(600):
            variant = random.choice(['chain3', 'chain4', 'mixed', 'prod_div', 'sum_div'])
            try:
                if variant == 'chain3':
                    a, b, c, d = (random.randint(5, 25) for _ in range(4))
                    val = ((a * b) + c) / d
                    if abs(val * 2 - round(val * 2)) < 1e-9 and 0 < val < 5000:
                        return f"(({a}*{b})+{c})/{d}", val
                elif variant == 'chain4':
                    a, b, c = random.randint(5,20), random.randint(5,20), random.randint(10,80)
                    d, e = random.randint(2,10), random.randint(5,30)
                    val = (((a * b) + c) / d) + e
                    if abs(val * 2 - round(val * 2)) < 1e-9 and val < 5000:
                        return f"((({a}*{b})+{c})/{d})+{e}", val
                elif variant == 'mixed':
                    a, b = random.randint(50, 200), random.randint(30, 100)
                    c, d = random.randint(3, 8), random.randint(20, 150)
                    val = (a + b) * c - d
                    return f"({a}+{b})*{c}-{d}", val
                elif variant == 'prod_div':
                    a, b, c = random.randint(15,99), random.randint(10,50), random.randint(5,25)
                    prod = a * b
                    if prod % c == 0:
                        return f"({a}*{b})/{c}", prod / c
                elif variant == 'sum_div':
                    a, b, c = random.randint(200,999), random.randint(50,200), random.randint(3,15)
                    s = a + b
                    if s % c == 0:
                        return f"({a}+{b})/{c}", s / c
            except Exception:
                continue
        a, b = random.randint(20, 99), random.randint(15, 60)
        return f"{a}*{b}", a * b


def _gen_sqrt(difficulty):
    limits = {'easy': (1, 15), 'medium': (12, 45), 'hard': (35, 150)}
    lo, hi = limits.get(difficulty, (1, 15))
    n = random.randint(lo, hi)
    return f"√{n*n}", n


def _gen_power(difficulty):
    if difficulty == 'easy':
        base, exp = random.randint(2, 9), 2
    elif difficulty == 'medium':
        base, exp = random.randint(5, 15), random.choice([2, 3])
    else:
        base, exp = random.randint(10, 25), random.choice([2, 3])
    return f"{base}^{exp}", base ** exp


def _gen_percent(difficulty):
    if difficulty == 'easy':
        pct = random.choice([10, 20, 25, 30, 40, 50])
    elif difficulty == 'medium':
        pct = random.choice([5, 10, 15, 20, 25, 30, 40, 50, 75])
    else:
        pct = random.choice([5, 10, 12, 15, 20, 24, 25, 30, 40, 48, 50, 60, 75, 80])
    divisor = 100 // math.gcd(int(pct), 100)
    number = divisor * random.randint(2, 30 if difficulty == 'easy' else 50)
    result = pct * number // 100
    return f"{pct}% от {number}", result


def _gen_missing_number(difficulty):
    """Найди пропущенное число: ___ + 15 = 47  →  22"""
    if difficulty == 'easy':
        op = random.choice(['+', '-'])
        if op == '+':
            b = random.randint(5, 30)
            result = random.randint(b + 5, b + 50)
            a = result - b
            task = f"___ + {b} = {result}"
        else:
            a = random.randint(20, 80)
            b = random.randint(5, a - 5)
            result = a - b
            task = f"{a} - ___ = {result}"
        return task, a if op == '+' else b

    elif difficulty == 'medium':
        op = random.choice(['+', '-', '*'])
        if op == '*':
            a = random.randint(2, 12)
            b = random.randint(2, 12)
            result = a * b
            # hide a or b randomly
            if random.random() < 0.5:
                task = f"___ × {b} = {result}"
                return task, a
            else:
                task = f"{a} × ___ = {result}"
                return task, b
        elif op == '+':
            b = random.randint(10, 80)
            result = random.randint(b + 10, b + 200)
            a = result - b
            task = f"___ + {b} = {result}"
            return task, a
        else:
            a = random.randint(50, 200)
            b = random.randint(10, a - 10)
            result = a - b
            task = f"{a} - ___ = {result}"
            return task, b

    else:  # hard
        # Two-step: ___ * 3 + 15 = 42  → answer 9
        multiplier = random.randint(2, 9)
        addition = random.randint(5, 50)
        missing = random.randint(5, 30)
        result = missing * multiplier + addition
        return f"___ × {multiplier} + {addition} = {result}", missing


# ─── PUBLIC API ──────────────────────────────────────────────────────────────

TASK_QUESTIONS = {
    'arith': "Вычисли выражение:",
    'sqrt': "Квадратный корень:",
    'power': "Возведи в степень:",
    'percent': "Найди процент:",
    'missing': "Найди пропущенное число:",
}


def generate_task(difficulty="medium", *, kind=None):
    """
    Возвращает (task_str, question_str, correct_answer_str).
    Типы заданий: арифметика, корень, степень, проценты, пропущенное число.
    """
    task_type = kind or random.choice(['arith', 'arith', 'sqrt', 'power', 'percent', 'missing'])

    if task_type == 'arith':
        expr, val = _gen_arith(difficulty)
        return expr, TASK_QUESTIONS['arith'], _format_answer(val)

    elif task_type == 'sqrt':
        expr, val = _gen_sqrt(difficulty)
        return expr, TASK_QUESTIONS['sqrt'], str(val)

    elif task_type == 'power':
        expr, val = _gen_power(difficulty)
        return expr, TASK_QUESTIONS['power'], str(val)

    elif task_type == 'percent':
        expr, val = _gen_percent(difficulty)
        return expr, TASK_QUESTIONS['percent'], str(val)

    else:  # missing
        expr, val = _gen_missing_number(difficulty)
        return expr, TASK_QUESTIONS['missing'], str(val)


def check_math_answer(user_answer, correct_answer):
    normalized = user_answer.strip().replace(',', '.').replace('−', '-')
    try:
        return Decimal(normalized) == Decimal(correct_answer)
    except InvalidOperation:
        return False


# ─── SELF-TEST ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    for d in ['easy', 'medium', 'hard']:
        print(f"\n--- {d.upper()} ---")
        for _ in range(8):
            t, q, a = generate_task(d)
            print(f"  {t:40s}  →  {a}")
