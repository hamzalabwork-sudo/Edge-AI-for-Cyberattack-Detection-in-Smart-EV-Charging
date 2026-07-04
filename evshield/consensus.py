"""PureChain PoA^2 consensus (Sec. III-B, Eq. 3-4): association-weighted
voting among N=7 validators.

Unlike the dual authority+association threshold used in this lab's earlier
Trustworthy-Edge/PoA2 paper, this paper's PoA2 is a single weighted-voting
condition: each validator's Association Score A_i = alpha*U_i + beta*H_i +
gamma*P_i (uptime, historical validation accuracy, peer endorsement) is
used to weight its approval vote, and a block commits once the
association-weighted "yes" votes clear a 2/3 supermajority of total
association weight plus one (Eq. 3).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Validator:
    validator_id: int
    uptime: float = 0.95            # U_i in [0, 1]
    validation_accuracy: float = 0.95  # H_i in [0, 1] -- historical correctness
    peer_endorsement: float = 0.95   # P_i in [0, 1]
    is_byzantine: bool = False
    alpha: float = 0.4
    beta: float = 0.4
    gamma: float = 0.2

    @property
    def association_score(self) -> float:
        """A_i = alpha*U_i + beta*H_i + gamma*P_i, alpha+beta+gamma=1."""
        return self.alpha * self.uptime + self.beta * self.validation_accuracy + self.gamma * self.peer_endorsement

    def update_reliability(self, honest_vote: bool, decay: float = 0.05, recovery: float = 0.01) -> None:
        """Historical validation accuracy H_i drifts based on vote honesty,
        feeding back into next round's Association Score."""
        if honest_vote:
            self.validation_accuracy = min(1.0, self.validation_accuracy + recovery)
        else:
            self.validation_accuracy = max(0.0, self.validation_accuracy - decay)


@dataclass
class ConsensusResult:
    committed: bool
    weighted_yes: float
    total_weight: float
    threshold: float
    approving_ids: list[int]


class PoA2Consensus:
    def __init__(self, validators: list[Validator]):
        self.validators = validators

    @property
    def n(self) -> int:
        return len(self.validators)

    def run_round(self, block_is_valid: bool, rng: np.random.Generator) -> ConsensusResult:
        """One PureChain consensus round (Eq. 3-4): honest validators vote
        according to the block's actual validity; Byzantine validators vote
        to force their preferred (usually wrong) outcome with high
        probability. Each validator's own accuracy score is updated based
        on whether its vote matched ground truth, so misbehavior is
        reflected in future rounds' Association Scores."""
        approvals: dict[int, bool] = {}
        for v in self.validators:
            if v.is_byzantine:
                approvals[v.validator_id] = bool(rng.random() < 0.9)  # tries to force approval regardless of validity
            else:
                approvals[v.validator_id] = block_is_valid

        total_weight = sum(v.association_score for v in self.validators)
        weighted_yes = sum(v.association_score for v in self.validators if approvals[v.validator_id])
        threshold = (2 / 3) * total_weight + 1
        committed = weighted_yes >= threshold

        approving_ids = [vid for vid, approved in approvals.items() if approved]

        for v in self.validators:
            honest_vote = approvals[v.validator_id] == block_is_valid
            v.update_reliability(honest_vote)

        return ConsensusResult(
            committed=committed, weighted_yes=weighted_yes, total_weight=total_weight,
            threshold=threshold, approving_ids=approving_ids,
        )


def make_validators(n: int, byzantine_ids: set[int] | None = None, seed: int = 0) -> list[Validator]:
    byzantine_ids = byzantine_ids or set()
    rng = np.random.default_rng(seed)
    validators = []
    for i in range(n):
        validators.append(Validator(
            validator_id=i,
            uptime=float(np.clip(rng.normal(0.97, 0.02), 0.7, 1.0)),
            validation_accuracy=float(np.clip(rng.normal(0.96, 0.02), 0.7, 1.0)),
            peer_endorsement=float(np.clip(rng.normal(0.95, 0.03), 0.7, 1.0)),
            is_byzantine=i in byzantine_ids,
        ))
    return validators
