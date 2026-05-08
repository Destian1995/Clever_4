def calculate_iq(answers_log, difficulty="medium"):
    """
    Рассчитывает IQ на основе 7 заданий на счёт в уме.
    Максимальный IQ зависит от уровня сложности:
      easy   → 80–110
      medium → 80–120
      hard   → 80–135
    """
    MAX_TOTAL = 7 * 15  # 105 (7 заданий × 15 очков максимум)

    IQ_CAPS = {
        'easy':   110,
        'medium': 120,
        'hard':   135,
    }
    iq_max = IQ_CAPS.get(difficulty, 120)
    iq_range = iq_max - 80  # диапазон над базой

    total_points = sum(e.get('points', 0) for e in answers_log if e.get('is_correct'))

    percentage = total_points / MAX_TOTAL if MAX_TOTAL else 0
    iq = 80 + round(percentage * iq_range)
    return max(80, min(iq_max, iq))
