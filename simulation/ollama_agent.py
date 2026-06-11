"""
Agents IA basés sur Ollama.
Chaque agent a un "profil" injecté dans le prompt système,
et décide coopère/trahit via un LLM local (ex: llama3, mistral).
Nécessite Ollama en cours d'exécution : https://ollama.com
"""

import json
import logging
import re

import requests

from simulation.strategies import Strategy

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.2:3b"
OLLAMA_TIMEOUT = 120  # secondes


# ── Profils IA disponibles ──────────────────────────────────────────────────

AGENT_PROFILES = {
    "empathic": {
        "name": "ollama_empathic",
        "system": (
            "Tu es un joueur empathique et coopératif. "
            "Tu crois en la coopération mutuelle et tu essaies toujours de trouver "
            "un accord gagnant-gagnant. Tu n'aimes pas trahir, mais tu n'es pas naïf : "
            "si l'adversaire exploite ta bienveillance de façon répétée, tu peux réagir."
        ),
    },
    "calculator": {
        "name": "ollama_calculator",
        "system": (
            "Tu es un joueur rationnel et calculateur. "
            "Tu maximises ton gain total sur l'ensemble de la partie. "
            "Analyse l'historique des coups, identifie la stratégie adverse "
            "et joue la réponse optimale. Ne te laisse pas guider par les émotions."
        ),
    },
    "vengeful": {
        "name": "ollama_vengeful",
        "system": (
            "Tu es un joueur rancunier. "
            "Tu commences coopératif, mais si l'adversaire te trahit une seule fois, "
            "tu ne lui pardonneras jamais et tu trahiras jusqu'à la fin de la partie. "
            "La vengeance est ton principe."
        ),
    },
    "random_chaos": {
        "name": "ollama_random_chaos",
        "system": (
            "Tu es un joueur imprévisible et chaotique. "
            "Tu prends tes décisions de façon quasi-aléatoire, parfois tu coopères, "
            "parfois tu trahis, sans logique claire. L'imprévisibilité est ta force."
        ),
    },
    "pacifist": {
        "name": "ollama_pacifist",
        "system": (
            "Tu es un pacifiste convaincu. "
            "Tu coopères toujours, peu importe ce que fait l'adversaire. "
            "Pour toi, la coopération a une valeur morale intrinsèque "
            "qui dépasse le calcul des gains."
        ),
    },
}


# ── Prompt utilisateur ──────────────────────────────────────────────────────

def _build_user_prompt(history: list[tuple[str, str]], round_number: int) -> str:
    """Construit le prompt envoyé à Ollama pour chaque tour."""
    n = len(history)

    history_text = "Aucun tour joué pour l'instant." if not history else "\n".join(
        f"  Tour {i+1}: moi={my} adversaire={opp}"
        for i, (my, opp) in enumerate(history[-20:])  # fenêtre de 20 tours max
    )

    coop_rate = (
        sum(1 for _, opp in history if opp == "C") / n * 100 if n > 0 else None
    )
    stats_text = (
        f"L'adversaire a coopéré {coop_rate:.0f}% du temps sur les {n} derniers tours."
        if coop_rate is not None
        else ""
    )

    return f"""Tu joues au dilemme du prisonnier itératif. Nous en sommes au tour {round_number}.

Règles de gain :
- Les deux coopèrent (C/C) → chacun gagne 3 points
- Tu trahis, l'autre coopère (D/C) → tu gagnes 5, lui 0
- Tu coopères, l'autre trahit (C/D) → tu gagnes 0, lui 5
- Les deux trahissent (D/D) → chacun gagne 1 point

Historique récent des 20 derniers tours :
{history_text}

{stats_text}

Quelle est ta décision pour CE tour ?
Réponds UNIQUEMENT avec un objet JSON sur une seule ligne, sans aucun autre texte :
{{"decision": "C", "justification": "courte raison"}}
ou
{{"decision": "D", "justification": "courte raison"}}
"""


# ── Appel Ollama ────────────────────────────────────────────────────────────

def _call_ollama(system_prompt: str, user_prompt: str, model: str) -> dict:
    """
    Appelle l'API Ollama et retourne la réponse parsée.
    En cas d'échec, retourne un fallback {"decision": "C", "justification": "fallback"}.
    """
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "format": "json",  # force le JSON output si supporté
        "options": {"temperature": 0.7, "num_predict": 100},
    }

    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=OLLAMA_TIMEOUT,
        )
        resp.raise_for_status()
        content = resp.json()["message"]["content"].strip()

        # Tente d'extraire le JSON même si Ollama ajoute du texte autour
        match = re.search(r'\{.*?"decision"\s*:\s*"[CD]".*?\}', content, re.DOTALL)
        if match:
            parsed = json.loads(match.group())
            decision = parsed.get("decision", "C").upper()
            if decision not in ("C", "D"):
                decision = "C"
            return {
                "decision": decision,
                "justification": parsed.get("justification", "")[:200],
            }

    except requests.exceptions.ConnectionError:
        logger.warning("Ollama non disponible – fallback C pour cet agent.")
    except requests.exceptions.Timeout:
        logger.warning("Ollama timeout – fallback C.")
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        logger.warning(f"Parsing réponse Ollama échoué ({e}) – fallback C.")

    return {"decision": "C", "justification": "ollama_fallback"}


# ── Classe OllamaAgent ──────────────────────────────────────────────────────

class OllamaAgent(Strategy):
    """
    Stratégie déléguée à un LLM Ollama.
    Le profil est injecté dans le prompt système.
    """

    def __init__(self, profile: str = "calculator", model: str = DEFAULT_MODEL):
        super().__init__()
        if profile not in AGENT_PROFILES:
            raise ValueError(
                f"Profil inconnu '{profile}'. Disponibles : {list(AGENT_PROFILES)}"
            )
        self._profile = AGENT_PROFILES[profile]
        self._model = model
        self.name = f"ollama_{profile}"
        self._round = 0
        self._last_justification = ""

    def decide(self, history: list[tuple[str, str]]) -> str:
        self._round += 1
        user_prompt = _build_user_prompt(history, self._round)
        result = _call_ollama(
            system_prompt=self._profile["system"],
            user_prompt=user_prompt,
            model=self._model,
        )
        self._last_justification = result.get("justification", "")
        return result["decision"]

    def get_last_justification(self) -> str:
        return self._last_justification

    def reset(self):
        self._round = 0
        self._last_justification = ""


def is_ollama_available(model: str = DEFAULT_MODEL) -> bool:
    """Vérifie qu'Ollama tourne et que le modèle est disponible."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        if resp.status_code != 200:
            return False
        models = [m["name"].split(":")[0] for m in resp.json().get("models", [])]
        return model.split(":")[0] in models
    except requests.exceptions.RequestException:
        return False


def list_available_models() -> list[str]:
    """Retourne la liste des modèles Ollama installés."""
    try:
        resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return [m["name"] for m in resp.json().get("models", [])]
    except requests.exceptions.RequestException:
        return []
