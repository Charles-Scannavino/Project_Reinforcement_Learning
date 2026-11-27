"""Non-learning reference agents."""

import numpy as np


class RandomAgent:
    def __init__(self, n_actions=5, seed=42):
        self.n_actions = n_actions
        self.rng = np.random.default_rng(seed)

    def choose_action_eval(self, state):
        return int(self.rng.integers(self.n_actions))


class BuyAndHoldAgent:
    def choose_action_eval(self, state):
        return 3


class CashAgent:
    def choose_action_eval(self, state):
        return 1


class ShortAgent:
    def choose_action_eval(self, state):
        return 0
