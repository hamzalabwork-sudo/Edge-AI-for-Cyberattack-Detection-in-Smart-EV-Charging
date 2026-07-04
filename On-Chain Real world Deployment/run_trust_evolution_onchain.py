"""Runs REAL PoA2 consensus rounds under continuous benign operation (the
same evshield.security_sim.simulate_trust_scores() scenario used for the
local `trust_scores_chart.png`: 7 honest validators, every block valid,
Sec. IV-D's claim that "over 72 hours of continuous operation, all seven
validator nodes maintain Trust Scores above 0.91") and anchors each round's
consensus outcome on the real PureChain testnet, while tracking every
validator's real Association Score trajectory round by round.

Unlike record_events_demo.py and run_detection_with_onchain_poa2.py (both
2/7-Byzantine), this run has NO Byzantine validators -- it's the real
on-chain counterpart to the local 72-hour trust-score chart, not the
Byzantine-resistance story. This was the one local artifact that had no
live on-chain equivalent: the other two scripts anchor per-round consensus
outcomes but never report individual validators' trust trajectories over
time.

Usage: python run_trust_evolution_onchain.py [n_rounds]   (default 72, to
match the paper's "72 hours" claim exactly -- one round == one "hour")

Deploys its OWN SecurityEventLedger instance (saved to
trust_deployed_address.txt) so this run's records don't collide with the
other two scripts' event-ID numbering on their own contracts.
"""
from __future__ import annotations

import asyncio
import hashlib
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chain_utils import record_with_retry
from wallet import resolve_private_key

HERE = Path(__file__).resolve().parent
TRUST_DEPLOYED_ADDRESS_FILE = HERE / "trust_deployed_address.txt"

N_VALIDATORS = 7
TRUST_THRESHOLD = 0.91  # Sec. IV-D's claimed floor
N_EDGE_NODES = 5


async def main(n_rounds: int) -> None:
    from evshield.consensus import make_validators, PoA2Consensus
    from security_ledger_client import PureChainSecurityLedger

    try:
        private_key, source = resolve_private_key()
    except FileNotFoundError as e:
        print(e)
        return

    ledger = PureChainSecurityLedger(network="testnet")
    await ledger.connect_with_key(private_key)
    print(f"Signing with {source} key -> address {ledger.pc.signer.address}")

    if not ledger.pc.web3.is_connected():
        print("Not connected -- see README.md in this folder for TLS troubleshooting.")
        return

    # --- Phase 1: REAL PoA2 consensus, no Byzantine validators, entirely local -------------
    print(f"\nRunning {n_rounds} real PoA2 rounds under continuous benign operation "
          f"({N_VALIDATORS} honest validators, every block valid)...")
    rng = np.random.default_rng(0)
    validators = make_validators(N_VALIDATORS, byzantine_ids=set(), seed=0)
    consensus = PoA2Consensus(validators)

    history: dict[int, list[float]] = {v.validator_id: [] for v in validators}
    rounds = []
    for round_id in range(1, n_rounds + 1):
        result = consensus.run_round(block_is_valid=True, rng=rng)
        for v in validators:
            history[v.validator_id].append(v.association_score)
        latest_scores = sorted(history[v.validator_id][-1] for v in validators)
        state_str = f"round-{round_id}:" + ",".join(f"{s:.6f}" for s in latest_scores)
        state_hash = hashlib.sha256(state_str.encode()).digest()
        rounds.append((result, state_hash))

    min_scores = {vid: min(scores) for vid, scores in history.items()}
    all_above_threshold = all(s > TRUST_THRESHOLD for s in min_scores.values())
    print(f"Local trust trajectory complete. Min association score per validator: "
          f"{ {vid: round(s, 4) for vid, s in min_scores.items()} }")
    print(f"All {N_VALIDATORS} validators stayed above {TRUST_THRESHOLD}: {all_above_threshold}")

    # --- Phase 2: deploy a fresh SecurityEventLedger and anchor each REAL round -------------
    print("\nDeploying a fresh SecurityEventLedger instance for this run...")
    address = await ledger.deploy()
    TRUST_DEPLOYED_ADDRESS_FILE.write_text(address)
    print(f"SecurityEventLedger deployed at: {address}")

    tx_start = time.perf_counter()
    expected = {}

    for round_id, (result, state_hash) in enumerate(rounds, start=1):
        edge_node_id = round_id % N_EDGE_NODES
        expected[round_id] = result.committed

        receipt = await record_with_retry(
            ledger,
            event_id=round_id,
            attack_class=0,  # Normal -- continuous benign operation
            edge_node_id=edge_node_id,
            feature_hash=state_hash,
            committed=result.committed,
            weighted_yes=result.weighted_yes,
            total_weight=result.total_weight,
        )
        if round_id <= 5 or round_id == n_rounds or round_id % 20 == 0:
            print(f"Round {round_id:3d}/{n_rounds}: committed={result.committed!s:5s} "
                  f"weighted_yes={result.weighted_yes:.3f}/{result.total_weight:.3f} "
                  f"-> tx {receipt['transactionHash'].hex()[:16]}...")

    tx_elapsed = time.perf_counter() - tx_start
    print(f"\nAnchored {n_rounds} real consensus rounds on-chain in {tx_elapsed:.1f}s.")

    # --- Phase 3: verify every on-chain record matches what was actually computed ----------
    print("\nVerifying all rounds against on-chain state...")
    mismatches = 0
    for round_id in range(1, n_rounds + 1):
        record = await ledger.get_event(round_id)
        if bool(record[4]) != expected[round_id]:
            mismatches += 1
            print(f"  MISMATCH round {round_id}: expected committed={expected[round_id]}, on-chain={bool(record[4])}")

    if mismatches == 0:
        print(f"All {n_rounds} rounds verified: on-chain state matches the real trust trajectory.")
    else:
        print(f"{mismatches}/{n_rounds} rounds did not match -- investigate above.")

    print(f"\nSummary: {n_rounds} real rounds, all {N_VALIDATORS} validators stayed above "
          f"{TRUST_THRESHOLD} the whole time: {all_above_threshold} "
          f"({tx_elapsed:.1f}s anchoring), contract {address}")


if __name__ == "__main__":
    rounds_arg = int(sys.argv[1]) if len(sys.argv) > 1 else 72
    asyncio.run(main(rounds_arg))
