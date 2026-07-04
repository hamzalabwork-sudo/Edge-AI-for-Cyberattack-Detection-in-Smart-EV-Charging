"""Runs REAL edge intrusion detection (the same evshield.models.HybridCNNBiLSTM
used for the local experiments in results/) and anchors each detected
security event -- not an abstract placeholder -- on the real PureChain
testnet: the predicted attack class, a hash of the input feature window
(the h(X) term of E = {y, ts, n_i, h(X)}, Sec. III-A), and the REAL PoA2
association-weighted consensus vote (Eq. 3-4) among 7 validators (2
Byzantine) on whether to commit that event.

A block is "valid" here iff the edge node's detection actually matches
ground truth -- i.e. it's a genuine event worth committing, not a false
alarm a well-behaved validator set should reject. This ties the on-chain
commit/reject outcome to the real model's real correctness on each sample,
rather than to a randomized coin flip (see record_events_demo.py for that
abstract version).

This is the edge-AI-integrated counterpart to Blockchain-as-Enforcer's
run_fl_with_onchain_poa2.py: an event is only committed on-chain if it's
backed by both a real hybrid-model detection AND a real weighted-vote
consensus outcome.

Usage: python run_detection_with_onchain_poa2.py [n_events]   (default 30)

Deploys its OWN SecurityEventLedger instance (saved to
detection_deployed_address.txt) so this run's records don't collide with
record_events_demo.py's event-ID numbering on the other contract.
"""
from __future__ import annotations

import asyncio
import hashlib
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chain_utils import record_with_retry
from wallet import resolve_private_key

HERE = Path(__file__).resolve().parent
DETECTION_DEPLOYED_ADDRESS_FILE = HERE / "detection_deployed_address.txt"

N_VALIDATORS = 7
BYZANTINE_FRACTION = 0.2  # 2/7, matches record_events_demo.py and the local simulation
N_EDGE_NODES = 5


async def main(n_events: int) -> None:
    from evshield.consensus import make_validators, PoA2Consensus
    from evshield.datasets.cic_ev_ids import load_cic_ev_ids
    from evshield.models import build_model, train_model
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

    # --- Phase 1: REAL hybrid-model training and detection, entirely local -----------------
    print("\nTraining the real 1D-CNN+BiLSTM hybrid detector (same as the local "
          "experiments in results/)...")
    ds = load_cic_ev_ids()
    model = build_model("hybrid", ds.n_features, ds.n_classes)
    t0 = time.perf_counter()
    train_model(model, ds.X_train, ds.y_train, epochs=15, lr=0.008, seed=0)
    train_elapsed = time.perf_counter() - t0

    n_events = min(n_events, len(ds.X_test))
    model.eval()
    with torch.no_grad():
        X_sample = torch.as_tensor(ds.X_test[:n_events], dtype=torch.float32)
        preds = model(X_sample).argmax(dim=1).cpu().numpy()
    y_true = ds.y_test[:n_events]
    accuracy = float((preds == y_true).mean())
    print(f"Trained in {train_elapsed:.1f}s. Detection accuracy on {n_events} held-out "
          f"events: {accuracy:.4f}")

    # --- Phase 2: REAL PoA2 consensus per event, entirely local -----------------------------
    rng = np.random.default_rng(0)
    n_byz = max(1, int(round(BYZANTINE_FRACTION * N_VALIDATORS)))
    validators = make_validators(N_VALIDATORS, byzantine_ids=set(range(n_byz)), seed=0)
    consensus = PoA2Consensus(validators)

    results = []
    for i in range(n_events):
        block_is_valid = bool(preds[i] == y_true[i])  # genuine detection vs. false alarm
        result = consensus.run_round(block_is_valid=block_is_valid, rng=rng)
        feature_hash = hashlib.sha256(ds.X_test[i].tobytes()).digest()
        results.append((block_is_valid, result, feature_hash))

    # --- Phase 3: deploy a fresh SecurityEventLedger and anchor each REAL outcome -----------
    print("\nDeploying a fresh SecurityEventLedger instance for this run...")
    address = await ledger.deploy()
    DETECTION_DEPLOYED_ADDRESS_FILE.write_text(address)
    print(f"SecurityEventLedger deployed at: {address}")

    tx_start = time.perf_counter()
    expected = {}

    for event_id, (block_is_valid, result, feature_hash) in enumerate(results, start=1):
        edge_node_id = event_id % N_EDGE_NODES
        expected[event_id] = result.committed

        receipt = await record_with_retry(
            ledger,
            event_id=event_id,
            attack_class=int(preds[event_id - 1]),
            edge_node_id=edge_node_id,
            feature_hash=feature_hash,
            committed=result.committed,
            weighted_yes=result.weighted_yes,
            total_weight=result.total_weight,
        )
        print(f"Event {event_id:3d}/{n_events}: true_detection={block_is_valid!s:5s} "
              f"weighted_yes={result.weighted_yes:.3f}/{result.total_weight:.3f} "
              f"-> committed={result.committed!s:5s} tx {receipt['transactionHash'].hex()[:16]}...")

    tx_elapsed = time.perf_counter() - tx_start
    print(f"\nAnchored {n_events} real detection events on-chain in {tx_elapsed:.1f}s.")

    # --- Phase 4: verify every on-chain record matches what was actually computed ----------
    print("\nVerifying all events against on-chain state...")
    mismatches = 0
    for event_id in range(1, n_events + 1):
        record = await ledger.get_event(event_id)
        if bool(record[4]) != expected[event_id]:
            mismatches += 1
            print(f"  MISMATCH event {event_id}: expected committed={expected[event_id]}, on-chain={bool(record[4])}")

    if mismatches == 0:
        print(f"All {n_events} events verified: on-chain consensus record matches the real detection outcome.")
    else:
        print(f"{mismatches}/{n_events} events did not match -- investigate above.")

    committed_count = sum(1 for v in expected.values() if v)
    print(f"\nSummary: detection accuracy {accuracy:.4f}, {committed_count}/{n_events} events "
          f"committed on-chain ({train_elapsed:.1f}s training + {tx_elapsed:.1f}s anchoring), "
          f"contract {address}")


if __name__ == "__main__":
    events_arg = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    asyncio.run(main(events_arg))
