from collections import defaultdict


LEVELS = ("easy", "medium", "hard")


class AdaptiveController:
    """Adjust a skill after consecutive answers at its current level."""

    def __init__(self):
        self._level = defaultdict(int)
        self._streak = defaultdict(int)

    def update(self, category, level, is_correct):
        rank = LEVELS.index(level)
        if rank != self._level[category]:
            self._level[category] = rank
            self._streak[category] = 0

        streak = self._streak[category]
        if is_correct:
            streak = max(0, streak) + 1
        else:
            streak = min(0, streak) - 1

        if streak >= 3 and rank < len(LEVELS) - 1:
            rank += 1
            streak = 0
        elif streak <= -2 and rank > 0:
            rank -= 1
            streak = 0

        self._level[category] = rank
        self._streak[category] = streak

    def get_difficulty_for(self, category):
        return LEVELS[self._level[category]]
