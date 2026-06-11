"""
Stratégies classiques du dilemme du prisonnier itératif.
Chaque stratégie est une classe avec une méthode `decide(history)`.
history = liste de tuples (my_move, opponent_move) des tours précédents.
Moves: "C" = coopère, "D" = trahit
"""

import random
from abc import ABC, abstractmethod


class Strategy(ABC):
    """Classe de base pour toutes les stratégies."""

    def __init__(self):
        self.name = self.__class__.__name__

    @abstractmethod
    def decide(self, history: list[tuple[str, str]]) -> str:
        """Retourne 'C' (coopère) ou 'D' (trahit)."""
        pass

    def reset(self):
        """Réinitialise l'état interne (si nécessaire) entre deux matchs."""
        pass


class AlwaysCooperate(Strategy):
    """Coopère toujours, quoi qu'il arrive."""

    def decide(self, history):
        return "C"


class AlwaysDefect(Strategy):
    """Trahit toujours, quoi qu'il arrive."""

    def decide(self, history):
        return "D"


class TitForTat(Strategy):
    """
    La stratégie d'Axelrod : coopère au premier tour,
    puis imite le dernier coup de l'adversaire.
    """

    def decide(self, history):
        if not history:
            return "C"
        return history[-1][1]  # imite le dernier coup adverse


class TitForTwoTats(Strategy):
    """
    Ne trahit que si l'adversaire a trahi deux fois de suite.
    Plus indulgente que TfT.
    """

    def decide(self, history):
        if len(history) < 2:
            return "C"
        last_two_opponent = [h[1] for h in history[-2:]]
        if last_two_opponent == ["D", "D"]:
            return "D"
        return "C"


class GrimTrigger(Strategy):
    """
    Coopère jusqu'à la première trahison adverse,
    puis trahit indéfiniment (rancunier).
    """

    def __init__(self):
        super().__init__()
        self._triggered = False

    def decide(self, history):
        if not self._triggered and history:
            if any(h[1] == "D" for h in history):
                self._triggered = True
        return "D" if self._triggered else "C"

    def reset(self):
        self._triggered = False


class Random(Strategy):
    """Choisit aléatoirement à chaque tour (50/50)."""

    def decide(self, history):
        return random.choice(["C", "D"])


class Pavlov(Strategy):
    """
    Win-Stay, Lose-Shift : répète son dernier coup si gain élevé,
    change sinon. Coopère au départ.
    """

    # Matrice de gains standard : (moi, adversaire) → gain_moi
    _PAYOFF = {("C", "C"): 3, ("C", "D"): 0, ("D", "C"): 5, ("D", "D"): 1}
    _WIN_THRESHOLD = 3  # gain ≥ 3 = "victoire"

    def decide(self, history):
        if not history:
            return "C"
        last_mine, last_opp = history[-1]
        gain = self._PAYOFF[(last_mine, last_opp)]
        if gain >= self._WIN_THRESHOLD:
            return last_mine  # répète
        return "D" if last_mine == "C" else "C"  # change


class Forgiving(Strategy):
    """
    Répond à la trahison par la trahison, mais retourne à la coopération
    après deux tours de coopération adverse (plus indulgente que GrimTrigger).
    """

    def decide(self, history):
        if not history:
            return "C"
        # Si les 2 derniers coups adverses sont "C", pardonne
        last_two = [h[1] for h in history[-2:]]
        if len(last_two) == 2 and all(m == "C" for m in last_two):
            return "C"
        return history[-1][1]  # sinon imite


class SuspiciousTitForTat(Strategy):
    """
    Comme TfT mais commence par trahir (méfiant par défaut).
    """

    def decide(self, history):
        if not history:
            return "D"
        return history[-1][1]


# Registre de toutes les stratégies codées disponibles
ALL_STRATEGIES = {
    "always_cooperate": AlwaysCooperate,
    "always_defect": AlwaysDefect,
    "tit_for_tat": TitForTat,
    "tit_for_two_tats": TitForTwoTats,
    "grim_trigger": GrimTrigger,
    "random": Random,
    "pavlov": Pavlov,
    "forgiving": Forgiving,
    "suspicious_tit_for_tat": SuspiciousTitForTat,
}
