def calculate_iq(answers_log):
    """
    Рассчитывает IQ на основе 7 заданий на счёт в уме.
    Максимум за задание — 15 очков (цепочки со скобками).
    """
    MAX_TOTAL = 7 * 15  # 105

    total_points = sum(e.get('points', 0) for e in answers_log if e.get('is_correct'))

    percentage = total_points / MAX_TOTAL if MAX_TOTAL else 0
    iq = 80 + round(percentage * 70)   # диапазон 80–150
    return max(80, min(150, iq))
