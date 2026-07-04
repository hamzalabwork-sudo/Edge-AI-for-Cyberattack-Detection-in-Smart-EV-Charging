# On-Chain Real-World Deployment

Real (not simulated) integration with the live PureChain testnet, using the
`purechainlib` SDK. This closes the one gap flagged in the main README: the
local `evshield.consensus` PoA² math (Eq. 3-4) is now also exercised against
a real chain, anchoring real edge-detection outcomes, not just run locally.

## Network

| | |
|---|---|
| RPC Endpoint | `https://purechainnode.com:8547` |
| Chain ID | `900520900520` |
| Currency | PCC (zero gas fees on all transactions) |
| Owner address | `0x6aDb63B9dBaa1e6df2bA2D16bA6273aE916D429A` (public only -- no private key is stored in this repo) |

## Status: working -- verified live on the real testnet

| | |
|---|---|
| Deployer (throwaway key, zero-gas, unfunded) | `0xaF6a039D99BB124e5e4a5425fA3e2391d0eC277a` |
| Abstract-consensus contract (`record_events_demo.py`) | `0x57f7334Bf432CCc3D75529B3CeDA5020890b0221` -- 50/50 real tx sent, 40 committed / 10 correctly rejected, 0 mismatches |
| **Real-detection contract (`run_detection_with_onchain_poa2.py`)** | `0xdf9c0b0db8705B38E9BD2FEe9187Bd06Edad52B6` -- 30/30 real hybrid-model detections anchored, 0 mismatches (see below) |
| **Trust-evolution contract (`run_trust_evolution_onchain.py`)** | `0xf9122FDA0909742148F612CAb2f67347727b9d23` -- 72/72 real consensus rounds anchored, 0 mismatches, all 7 validators verified above the 0.91 trust floor throughout (see below) |

### Real detection + on-chain PoA2 result (`run_detection_with_onchain_poa2.py 30`)

The real `evshield.models.HybridCNNBiLSTM` was trained from scratch (10.4s,
CPU) and evaluated on 30 held-out synthetic CIC-EV-IDS windows, reaching
**93.3% accuracy**. Each of the 30 predictions was fed into a real
`evshield.consensus.PoA2Consensus` round (7 validators, 2 Byzantine, Eq. 3-4)
where block validity = whether the edge node's detection actually matched
ground truth -- i.e., a genuine event worth committing vs. a false alarm a
well-behaved validator set should reject. **28/30 events were committed
on-chain** (the 2 rejections correspond exactly to the 2 misclassified test
samples), anchored in 62.0s including one transient nonce-race retry, and
every single on-chain record was read back afterward and confirmed to
exactly match what was actually computed -- 0 mismatches.

This mirrors the sibling `Blockchain-as-Enforcer` repo's
`run_fl_with_onchain_poa2.py`: the on-chain commit/reject outcome is driven
by a real model's real correctness on real (synthetic) data, not a
randomized placeholder.

### Real trust-score evolution over 72 real rounds (`run_trust_evolution_onchain.py 72`)

The local simulation's `trust_scores_chart.png` (Sec. IV-D: "over 72 hours
of continuous operation, all seven validator nodes maintain Trust Scores
above 0.91") only ever ran locally -- neither `record_events_demo.py` nor
`run_detection_with_onchain_poa2.py` reports individual validators' trust
trajectories, both being 2/7-Byzantine scenarios about consensus
robustness rather than benign-operation trust stability. This script closes
that gap: 7 **honest** validators, every block valid (matching the paper's
benign scenario exactly), run for 72 real on-chain rounds (one round per
paper "hour"). Minimum Association Score per validator across all 72
rounds: `{0: 0.970, 1: 0.965, 2: 0.980, 3: 0.951, 4: 0.938, 5: 0.954, 6:
0.977}` -- **all seven stayed above 0.91 the entire time**, anchored in
185.0s (including 12 transient nonce-race retries, the most of any run so
far given the longer transaction sequence) with all 72 on-chain records
verified to exactly match the real trajectory -- 0 mismatches.

### Abstract consensus at scale (`record_events_demo.py 50`)

A separate run exercised the PoA2 voting math itself at higher volume, with
each block's validity drawn from a ~85%/15% valid/invalid mix (matching
`Blockchain-as-Enforcer`'s equivalent demo): 50 real transactions in 113.9s,
including 5 transient nonce-race retries (see below), 40 committed / 10
correctly rejected, and all 50 on-chain records verified to exactly match
what was sent.

Why there's no "8-method ablation" script here (unlike `Blockchain-as-Enforcer`):
this paper's local simulation only defines one consensus mechanism (PoA²)
-- there's no vanilla/Krum/trimmed-mean/median aggregation comparison to
close a gap for. The "with/without blockchain" row in Table VIII's ablation
is an accuracy/latency claim (adding consensus costs nothing in detection
accuracy), not a consensus-outcome claim, so it doesn't need on-chain
reproduction to remain true.

### The TLS interception issue (same recurring problem as the sibling repos)

Connecting from this machine initially failed:

```
SSL: CERTIFICATE_VERIFY_FAILED: Basic Constraints of CA cert not marked critical
```

Diagnosis (via `openssl s_client -connect purechainnode.com:8547`): the
certificate actually reaching this machine was issued by **"Avast Web/Mail
Shield Root"**, not by PureChain -- the same local antivirus TLS-interception
issue documented in `Blockchain-as-Enforcer`'s on-chain README. **Resolution:**
disabling Avast's shields (tray icon -> "Avast shields control" -> "Disable
for 10 minutes") let the real PureChain certificate through; no
certificate-validation code was changed.

Run `python test_connection.py` (no private key required, read-only) to
check current connectivity status.

### A transient nonce race condition (same as the sibling repos)

PureChain's on-demand block production can leave
`eth_getTransactionCount("latest")` briefly behind a just-confirmed
transaction, so back-to-back transactions collide on nonces --
`nonce too low` and `replacement transaction underpriced` are two symptoms
of the same underlying race (PureChain is always zero-gas, so there's no fee
bump that could ever satisfy a real "replacement"). Both runs above hit this
race a handful of times and recovered cleanly every time via the shared
`record_with_retry()` helper in `chain_utils.py` (never exceeding 1 retry).

## Signing key handling

**No private key is ever pasted into chat, printed, or committed.**
`wallet.py` resolves which key to sign with, in priority order:

1. **`.wallet/owner_key.txt`** -- if you want deployments/transactions
   attributed to `0x6aDb...29A` specifically, create this file *yourself*,
   outside of any chat session. This whole `.wallet/` directory is
   gitignored (see the repo's `.gitignore`: `**/.wallet/`), so it can never
   be committed by accident.
2. **`.wallet/deployer_key.txt`** -- a fresh, locally-generated throwaway
   keypair (created by `setup_wallet.py`, no chat involvement, no funding
   needed since PureChain is zero-gas). Used automatically if no owner key
   file is present -- this is what produced the results above.

All scripts that send transactions print which key source they're using
(owner vs. throwaway) and the resulting public address -- never the key
itself -- and warn if an `owner_key.txt` doesn't actually correspond to the
configured `OWNER_ADDRESS`.

## Scripts

1. `python setup_wallet.py` -- generates the throwaway deployer key (skip if using your own key)
2. `python test_connection.py` -- read-only connectivity check, no key needed
3. `python deploy_security_ledger.py` -- deploys `contracts/SecurityEventLedger.sol`, saves the address
4. `python record_events_demo.py [n_events]` -- runs `n_events` real PoA2
   rounds using the *abstract* `Validator`/`PoA2Consensus` classes (no real
   detection model behind them -- block validity is randomized ~85%/15%
   valid/invalid), anchors each on-chain, then reads every one back and
   verifies it matches exactly what was sent.
5. `python run_detection_with_onchain_poa2.py [n_events]` -- the
   detection-integrated version: trains the real `HybridCNNBiLSTM` on the
   synthetic CIC-EV-IDS data (same as `experiments/run_ablation.py`),
   classifies held-out events, runs real PoA2 consensus per event (block
   validity = whether the detection matches ground truth), and anchors
   every event's real outcome on a freshly-deployed `SecurityEventLedger`.
6. `python run_trust_evolution_onchain.py [n_rounds]` (default 72) -- the
   benign-operation counterpart: 7 honest validators, every block valid,
   real per-round Association Scores tracked and anchored on-chain, closing
   the gap left by the local-only `trust_scores_chart.png` (Sec. IV-D).
- `chain_utils.py` -- the shared `record_with_retry()` helper (see "A
  transient nonce race condition" above) used by scripts 4-6.
- `security_ledger_client.py` -- thin `purechainlib` wrapper
  (`PureChainSecurityLedger`) mirroring `Blockchain-as-Enforcer`'s
  `PureChainTrustLedger` for this repo's event data model.
- `contracts/SecurityEventLedger.sol` -- the on-chain contract: records
  `{eventId, attackClass, edgeNodeId, featureHash, committed,
  weightedYesScaled, totalWeightScaled, timestamp}` per event and emits
  `SecurityEventCommitted`/`SecurityEventRejected`.
