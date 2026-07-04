"""Runs real PoA2 consensus rounds (evshield.consensus -- the same logic
used in the local simulation, Eq. 3-4) over synthetic security-event blocks
and anchors each round's commit/reject decision on the real, deployed
SecurityEventLedger contract. Then reads every record back from-chain to
prove it was genuinely persisted.

Usage: python record_events_demo.py [n_events]   (default 5)

Each block is randomly valid (~85%, a genuine detected event worth
committing) or invalid (~15%, a false alarm a well-behaved validator set
should reject), so a longer run produces a realistic mix of
committed/rejected on-chain records rather than repeating one trivial
outcome. This is the abstract-consensus counterpart to
run_detection_with_onchain_poa2.py, which anchors real hybrid-model
detections instead of randomized block validity.

Run setup_wallet.py (or create .wallet/owner_key.txt yourself) and
deploy_security_ledger.py first.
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
DEPLOYED_ADDRESS_FILE = HERE / "deployed_address.txt"

N_VALIDATORS = 7
BYZANTINE_FRACTION = 0.2
VALID_BLOCK_PROB = 0.85
N_EDGE_NODES = 5


async def main(n_events: int) -> None:
    if not DEPLOYED_ADDRESS_FILE.exists():
        print("No deployed contract found -- run deploy_security_ledger.py first.")
        return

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

    address = DEPLOYED_ADDRESS_FILE.read_text().strip()
    factory_source = (HERE / "contracts" / "SecurityEventLedger.sol").read_text()
    factory = await ledger.pc.contract(factory_source)
    ledger.contract = factory.attach(address)
    print(f"Attached to SecurityEventLedger at {address}")
    print(f"Sending {n_events} real transactions (zero gas)...\n")

    rng = np.random.default_rng(0)
    n_byz = max(1, int(round(BYZANTINE_FRACTION * N_VALIDATORS)))
    validators = make_validators(N_VALIDATORS, byzantine_ids=set(range(n_byz)), seed=0)
    consensus = PoA2Consensus(validators)

    start = time.perf_counter()
    committed_count = 0
    expected_committed: dict[int, bool] = {}

    for event_id in range(1, n_events + 1):
        block_is_valid = bool(rng.random() < VALID_BLOCK_PROB)
        result = consensus.run_round(block_is_valid=block_is_valid, rng=rng)
        attack_class = int(rng.integers(0, 6))
        edge_node_id = event_id % N_EDGE_NODES
        feature_hash = hashlib.sha256(f"event-{event_id}".encode()).digest()

        receipt = await record_with_retry(
            ledger,
            event_id=event_id,
            attack_class=attack_class,
            edge_node_id=edge_node_id,
            feature_hash=feature_hash,
            committed=result.committed,
            weighted_yes=result.weighted_yes,
            total_weight=result.total_weight,
        )
        tx_hash = receipt["transactionHash"].hex()
        expected_committed[event_id] = result.committed
        committed_count += int(result.committed)

        print(f"Event {event_id:4d}/{n_events}: block_valid={block_is_valid!s:5s} "
              f"committed={result.committed!s:5s} weighted_yes={result.weighted_yes:.3f}/"
              f"{result.total_weight:.3f} -> tx {tx_hash[:16]}...")

    elapsed = time.perf_counter() - start
    print(f"\nSent {n_events} transactions in {elapsed:.1f}s "
          f"({committed_count} committed, {n_events - committed_count} rejected).")

    print("\nReading all records back on-chain to verify persistence...")
    mismatches = 0
    for event_id in range(1, n_events + 1):
        record = await ledger.get_event(event_id)
        on_chain_committed = bool(record[4])
        if on_chain_committed != expected_committed[event_id]:
            mismatches += 1
            print(f"  MISMATCH event {event_id}: expected committed={expected_committed[event_id]}, "
                  f"on-chain={on_chain_committed}")

    if mismatches == 0:
        print(f"All {n_events} events verified: on-chain state matches what was sent, exactly.")
    else:
        print(f"{mismatches}/{n_events} events did NOT match what was sent -- investigate above.")


if __name__ == "__main__":
    events_arg = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    asyncio.run(main(events_arg))
