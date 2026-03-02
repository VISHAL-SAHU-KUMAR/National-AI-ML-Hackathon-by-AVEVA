from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Callable
import math
import random


Objective = Dict[str, float]
Parameters = Dict[str, float]


@dataclass
class Signature:
    context: str
    parameters: Parameters
    outcomes: Objective
    energy_trace: List[float]
    bounds: Dict[str, Tuple[float, float]]
    confidence: float


def normalize_vector(x: List[float]) -> List[float]:
    m = sum(x) / len(x) if x else 0.0
    v = sum((xi - m) ** 2 for xi in x) / len(x) if x else 0.0
    s = math.sqrt(v) if v > 0 else 1.0
    return [(xi - m) / s for xi in x]


def distance(a: List[float], b: List[float]) -> float:
    la = normalize_vector(a)
    lb = normalize_vector(b)
    n = min(len(la), len(lb))
    if n == 0:
        return 0.0
    return math.sqrt(sum((la[i] - lb[i]) ** 2 for i in range(n)) / n)


def is_dominated(x: Objective, y: Objective, maximize: List[str], minimize: List[str]) -> bool:
    better_or_equal = True
    strictly_better = False
    for k in maximize:
        if x[k] > y[k]:
            better_or_equal = False
            break
        if x[k] < y[k]:
            strictly_better = True
    if better_or_equal:
        for k in minimize:
            if x[k] < y[k]:
                better_or_equal = False
                break
            if x[k] > y[k]:
                strictly_better = True
    return better_or_equal and strictly_better


def pareto_front(signatures: List[Signature], maximize: List[str], minimize: List[str]) -> List[Signature]:
    front = []
    for i, s in enumerate(signatures):
        dominated = False
        for j, t in enumerate(signatures):
            if i == j:
                continue
            if is_dominated(s.outcomes, t.outcomes, maximize, minimize):
                dominated = True
                break
        if not dominated:
            front.append(s)
    return front


class SignatureRegistry:
    def __init__(self) -> None:
        self._signatures: Dict[str, List[Signature]] = {}
        self._history: List[Signature] = []

    def add(self, signature: Signature) -> None:
        ls = self._signatures.setdefault(signature.context, [])
        ls.append(signature)
        self._history.append(signature)

    def list(self, context: str) -> List[Signature]:
        return list(self._signatures.get(context, []))

    def pareto(self, context: str, maximize: List[str], minimize: List[str]) -> List[Signature]:
        return pareto_front(self.list(context), maximize, minimize)

    def best_match_by_trace(self, context: str, trace: List[float]) -> Optional[Signature]:
        candidates = self.list(context)
        if not candidates:
            return None
        scored = sorted(candidates, key=lambda s: distance(s.energy_trace, trace))
        return scored[0]

    def update_if_better(self, context: str, new_sig: Signature, maximize: List[str], minimize: List[str]) -> bool:
        current = self.list(context)
        dominated = False
        for s in current:
            if is_dominated(s.outcomes, new_sig.outcomes, maximize, minimize):
                dominated = True
                break
        self.add(new_sig)
        return dominated


class AdaptiveTargetPolicy:
    def __init__(self, energy_cap: float, carbon_cap: float, quality_min: float, yield_min: float) -> None:
        self.energy_cap = energy_cap
        self.carbon_cap = carbon_cap
        self.quality_min = quality_min
        self.yield_min = yield_min
        self.weights: Dict[str, float] = {"quality": 0.4, "yield": 0.3, "energy": 0.2, "carbon": 0.1}

    def adjust(self, emission_factor: float, tou_multiplier: float) -> None:
        self.carbon_cap = self.energy_cap * emission_factor
        w = self.weights
        if tou_multiplier > 1.2:
            w["energy"] = min(0.35, w["energy"] + 0.1)
            w["quality"] = max(0.3, w["quality"] - 0.05)
        else:
            w["quality"] = min(0.5, w["quality"] + 0.05)
            w["energy"] = max(0.2, w["energy"] - 0.05)

    def reprioritize(self, new_weights: Dict[str, float]) -> None:
        s = sum(new_weights.values())
        if s <= 0:
            return
        self.weights = {k: v / s for k, v in new_weights.items()}


@dataclass
class HumanFeedback:
    context: str
    action: str
    details: Dict[str, float]


class HumanFeedbackLog:
    def __init__(self) -> None:
        self._log: List[HumanFeedback] = []

    def record(self, fb: HumanFeedback) -> None:
        self._log.append(fb)

    def last(self) -> Optional[HumanFeedback]:
        if not self._log:
            return None
        return self._log[-1]


class OptimizationEngine:
    def __init__(self, registry: SignatureRegistry, policy: AdaptiveTargetPolicy) -> None:
        self.registry = registry
        self.policy = policy

    def compute_pareto(self, context: str) -> List[Signature]:
        return self.registry.pareto(context, maximize=["quality", "yield", "performance"], minimize=["energy", "carbon"])

    def deviation_score(self, context: str, current_trace: List[float]) -> float:
        ref = self.registry.best_match_by_trace(context, current_trace)
        if ref is None:
            return 0.0
        return distance(ref.energy_trace, current_trace)

    def recommend(self, context: str, current_params: Parameters, current_trace: List[float]) -> Tuple[Parameters, Dict[str, float]]:
        ref = self.registry.best_match_by_trace(context, current_trace)
        if ref is None:
            return current_params, {"reason": 0.0}
        rec: Parameters = {}
        for k, v in current_params.items():
            if k in ref.parameters:
                target = ref.parameters[k]
                low, high = ref.bounds.get(k, (v - 1.0, v + 1.0))
                step = 0.2 * (target - v)
                nv = max(low, min(high, v + step))
                rec[k] = nv
            else:
                rec[k] = v
        expected = sum(ref.outcomes.get(k, 0.0) * self.policy.weights.get(k, 0.0) for k in ["quality", "yield", "performance"]) \
                   - sum(ref.outcomes.get(k, 0.0) * self.policy.weights.get(k, 0.0) for k in ["energy", "carbon"])
        return rec, {"score": expected}

    def update_signatures(self, context: str, new_signature: Signature) -> bool:
        return self.registry.update_if_better(context, new_signature, maximize=["quality", "yield", "performance"], minimize=["energy", "carbon"])


def simulate_signature(context: str, params: Parameters, bounds: Dict[str, Tuple[float, float]]) -> Signature:
    q = max(0.0, min(1.0, 0.6 + 0.4 * random.random()))
    y = max(0.0, min(1.0, 0.5 + 0.5 * random.random()))
    p = max(0.0, min(1.0, 0.5 + 0.5 * random.random()))
    e = 150 + 100 * random.random()
    c = e * (0.6 + 0.4 * random.random()) / 1000.0
    outcomes = {"quality": q, "yield": y, "performance": p, "energy": e, "carbon": c}
    trace = [max(10.0, 50.0 + 30.0 * math.sin(i / 4.0) + 15.0 * random.random()) for i in range(40)]
    return Signature(context=context, parameters=params, outcomes=outcomes, energy_trace=trace, bounds=bounds, confidence=0.8)
