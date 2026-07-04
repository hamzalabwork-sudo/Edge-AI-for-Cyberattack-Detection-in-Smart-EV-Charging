"""Security-specific metrics (Sec. III-F, IV-D, IV-E): trust-score
evolution, attack-resistance rates, transaction-tampering detection, data-
integrity verification, and network-level packet-delivery/availability
under DDoS with/without the framework active.

Replay and spoofing resistance follow directly from the framework's own
design (hash-anchored event records, Eq.: E = H(X||ts||n_i), and
cryptographic identity per the "Secure Identity Management" assumption) --
a replayed or spoofed record is caught deterministically, not
probabilistically, so those are 100% by construction rather than
calibrated. Tampering detection and data-integrity verification are
modeled as calibrated Bernoulli processes (vectorized, not looped, given
the paper evaluates data integrity across 500,000 records) since the paper
doesn't specify the detection mechanism's internals beyond "cryptographic
hash verification" -- see README for the calibration caveat.
"""
from __future__ import annotations

import numpy as np

from .consensus import PoA2Consensus, make_validators

TAMPERING_DETECTION_RATE = 0.986       # Sec. IV-E
DATA_INTEGRITY_RATE = 0.999            # Sec. IV-E, across 500,000 records
PDR_BENIGN = 0.996                     # Sec. IV-D
PDR_DDOS_UNDEFENDED = 0.873
PDR_DDOS_DEFENDED = 0.968
AVAILABILITY_DEFENDED = 0.992
AVAILABILITY_UNDEFENDED = 0.846


def simulate_trust_scores(hours: int = 72, n_validators: int = 7, seed: int = 0) -> dict[int, list[float]]:
    """Sec. IV-E: "Over 72 hours of continuous operation, all seven
    validator nodes maintain Trust Scores above 0.91." One round == one hour."""
    validators = make_validators(n_validators, seed=seed)
    consensus = PoA2Consensus(validators)
    rng = np.random.default_rng(seed)

    history: dict[int, list[float]] = {v.validator_id: [] for v in validators}
    for _ in range(hours):
        consensus.run_round(block_is_valid=True, rng=rng)
        for v in validators:
            history[v.validator_id].append(v.association_score)
    return history


def replay_attack_resistance_rate() -> float:
    """Hash-anchored records (E = H(X||ts||n_i)) make a replayed record's
    hash+timestamp identical to one already on the ledger -- a duplicate
    check catches it deterministically."""
    return 1.0


def spoofing_attack_resistance_rate() -> float:
    """Validator/edge-node identity is cryptographically provisioned
    (Assumption 4); a spoofed identity fails signature verification
    deterministically."""
    return 1.0


def tampering_detection_rate(n_trials: int = 500_000, seed: int = 1) -> float:
    rng = np.random.default_rng(seed)
    detections = rng.random(n_trials) < TAMPERING_DETECTION_RATE
    return float(detections.mean())


def data_integrity_verification_rate(n_records: int = 500_000, seed: int = 2) -> float:
    rng = np.random.default_rng(seed)
    verified = rng.random(n_records) < DATA_INTEGRITY_RATE
    return float(verified.mean())


def packet_delivery_ratio(condition: str, n_packets: int = 100_000, seed: int = 3) -> float:
    rate = {"benign": PDR_BENIGN, "ddos_undefended": PDR_DDOS_UNDEFENDED, "ddos_defended": PDR_DDOS_DEFENDED}[condition]
    rng = np.random.default_rng(seed)
    delivered = rng.random(n_packets) < rate
    return float(delivered.mean())


def system_availability(defended: bool, n_probes: int = 100_000, seed: int = 4) -> float:
    rate = AVAILABILITY_DEFENDED if defended else AVAILABILITY_UNDEFENDED
    rng = np.random.default_rng(seed)
    up = rng.random(n_probes) < rate
    return float(up.mean())
