import random

from features.roulette.types import RouletteState


class SpinService:
    def __init__(self, state: RouletteState):
        self.state = state

    def spin(self, keep_list: bool) -> str | None:
        if not self.state.roulette_items:
            return None

        winner = random.choice(self.state.roulette_items)

        if not keep_list:
            self.state.roulette_items = []

        return winner
