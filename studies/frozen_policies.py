"""Politiques E15 et E16 appliquées à un portefeuille commun, à poids gelés."""

import numpy as np
import torch

from src.rl_trading.io import require

FILTERS = ("seuil", "confirmation", "combine")
ENSEMBLES = ("vote", "moyenne_q")
THRESHOLD = 0.10


def relative_scores(scores):
    """Normaliser par l'amplitude des Q dans l'état courant, pour chaque agent."""
    low = scores.min(axis=1, keepdims=True)
    span = scores.max(axis=1, keepdims=True) - low
    return np.divide(scores - low, span, out=np.zeros_like(scores), where=span > 0)


class FrozenPolicy:
    """Une instance par épisode, initialisée à la position cash du simulateur."""

    def __init__(self, networks, positions, method):
        require(method in (*FILTERS, *ENSEMBLES), "Méthode inconnue")
        require(len(networks) == (1 if method in FILTERS else 3), "Nombre de membres")
        self.networks = networks
        self.method = method
        self.n_actions = len(positions)
        self.current = positions.index(0)
        self.pending = None

    def select(self, scores):
        scores = np.asarray(scores, dtype=float)
        require(
            scores.shape == (len(self.networks), self.n_actions)
            and np.isfinite(scores).all(),
            "Dimensions ou valeurs Q invalides",
        )
        if self.method in ENSEMBLES:
            if self.method == "vote":
                totals = np.bincount(scores.argmax(axis=1), minlength=self.n_actions)
            else:
                totals = relative_scores(scores).mean(axis=0)
            winners = np.flatnonzero(totals == totals.max())
            if self.current not in winners:
                self.current = int(winners[0])
            return self.current

        best = int(scores[0].argmax())
        advantage = relative_scores(scores)[0]
        if self.method in ("seuil", "combine") and (
            advantage[best] - advantage[self.current] < THRESHOLD
        ):
            best = self.current
        if self.method == "seuil" or self.pending == best:
            self.current = best
        self.pending = best
        return self.current

    @torch.inference_mode()
    def choose_action_eval(self, state):
        tensor = torch.as_tensor(state, dtype=torch.float32).unsqueeze(0)
        scores = torch.stack([network(tensor)[0] for network in self.networks])
        return self.select(scores.numpy())
