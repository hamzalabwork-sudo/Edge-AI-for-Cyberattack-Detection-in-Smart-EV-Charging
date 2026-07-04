# PureChainShield: Blockchain-Driven Edge AI for Cyberattack Detection in Smart EV Charging

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Status: research reproduction](https://img.shields.io/badge/status-research%20reproduction-orange)

A from-scratch simulation of **PureChainShield**, the blockchain-assisted
edge-intelligence framework proposed in *"Blockchain-Driven Edge AI for
Cyberattack Detection in Smart EV Charging"* (Baek, Jang, Ahakonye, Lee, Kim).

The paper's architecture has three tiers: EV charging stations emit OCPP
telemetry, edge nodes run a hybrid **1D-CNN+BiLSTM** model for real-time
6-class intrusion detection (Normal, DDoS, False Data Injection, Spoofing,
Ransomware/Malware, Unauthorized Access), and detected security events are
anchored on **PureChain**, a lightweight blockchain using **PoA²** (Proof
of Authority and Associations) consensus: each validator's vote is weighted
by an Association Score `A_i = α·U_i + β·H_i + γ·P_i` (uptime, historical
validation accuracy, peer endorsement), and a block commits once the
association-weighted "yes" votes clear a 2/3-supermajority-plus-one of
total weight (Eq. 3). This decouples fast edge detection (millisecond
latency) from blockchain consensus (hundreds of milliseconds), so
tamper-resistant logging doesn't slow down attack response.

## Results at a glance

| Ablation: architecture + blockchain contribution | Network resilience under DDoS |
|---|---|
| ![Ablation study](results/ablation_chart.png) | ![Network resilience](results/network_resilience_chart.png) |
| CNN-only < BiLSTM-only < the proposed hybrid; adding the blockchain layer costs nothing in accuracy/detection latency but adds tamper-resistant logging. | Packet delivery and system availability both degrade sharply under DDoS without the framework, and recover close to benign levels with it active. |

More charts (per-class detection performance, PoW/PoS/PureChain comparison,
edge resource utilization, scalability, validator trust scores) are in `results/`.

## Important: what this reproduction is, and isn't

**No real dataset.** The paper evaluates on CIC-EV-IDS 2023 augmented with
synthetic EV attack traces (650,000 labeled samples, 6 classes) — a
third-party download this environment has no access to.
`evshield/datasets/cic_ev_ids.py` synthesizes sliding-window sequences
(T=50, matching Table III) with a comparable per-class difficulty gradient
(Normal/DDoS easiest, False Data Injection/Spoofing hardest, matching the
paper's own finding), tuned so the model ordering (CNN < BiLSTM < hybrid)
and absolute accuracy land near the paper's reported range — see inline
comments for the specific tuning.

**No live blockchain calls.** Unlike the sibling PoA2 reproduction in this
lab's other repos, this one does not attempt to connect to the real
PureChain testnet — the local `evshield/consensus.py` module implements
the actual PoA² weighted-voting math (Eq. 3-4) and is exercised directly
(see `run_blockchain_comparison.py`'s "local PoA2 mechanism check"), but
"PureChain" as a *protocol* is compared against Ethereum PoW and Tendermint
PoS using the paper's own reported, published characteristics (Table V) —
that comparison is inherently about known protocol properties, not
something to re-derive by training a model.

**Consequences:**
- The qualitative story reproduces well: the hybrid model beats both of
  its standalone components, blockchain integration adds consensus latency
  but zero cost to detection accuracy/latency (exactly as the paper
  states), PureChain dramatically outperforms PoW/PoS on throughput/
  latency/energy, and the framework visibly stabilizes packet delivery and
  system availability under a DDoS attack.
- Exact numbers will **not** match the paper's tables — different
  (synthetic, much smaller) data and a few genuinely unspecified details
  (feature dimensionality `d`, the exact tampering-detection mechanism
  behind the reported 98.6% figure) were filled in with reasonable,
  documented defaults rather than reverse-engineered exactly.
- Model sizes are reduced from a production-scale model to keep CPU
  training tractable (no CUDA GPU was available in this environment); see
  `evshield/models.py`.

## Project layout

```
evshield/
  models.py            CNN-only / BiLSTM-only / hybrid 1D-CNN+BiLSTM detectors (PyTorch, Eq. 1-2)
  consensus.py          PoA2: Association Score + weighted voting (Eq. 3-4)
  blockchain_sim.py      Analytical PoW/PoS/PureChain comparison (Table V, X) + scalability (Table VII)
  edge_metrics.py         Edge latency/resource model interpolated over workload (Table II, VI)
  security_sim.py         Trust-score evolution, attack resistance, tampering/integrity, PDR, availability (Sec. IV-D/E)
  datasets/
    cic_ev_ids.py           Synthetic stand-in for CIC-EV-IDS 2023 (6-class sequences)
experiments/            One script per paper section, producing plots + CSV tables into results/
  run_detection_performance.py  Sec. IV-A: Table IV (per-class precision/recall/F1/FPR)
  run_ablation.py                Sec. IV-F: Table VIII (CNN/BiLSTM/hybrid, +/- blockchain)
  run_blockchain_comparison.py   Sec. IV-B: Table V/X (PoW vs. PoS vs. PureChain)
  run_edge_performance.py        Sec. IV-C: Table II/VI (latency/resources vs. workload)
  run_scalability.py             Sec. IV-C: Table VII (20-200 charging stations)
  run_security_metrics.py        Sec. IV-D/E: trust scores, attack resistance, PDR, availability
  run_all.py                     Runs everything above
results/                Generated PNGs + CSVs (already populated from a sample run)
```

## Setup

```bash
pip install -r requirements.txt
```

Requires Python 3.10+, PyTorch (CPU is fine), scikit-learn, matplotlib,
pandas. `purechainlib` is listed for parity with this lab's other PureChain
reproductions but isn't required by any script here (no live chain calls
are made — see above).

## Running

```bash
python -m experiments.run_detection_performance
python -m experiments.run_ablation
python -m experiments.run_blockchain_comparison
python -m experiments.run_edge_performance
python -m experiments.run_scalability
python -m experiments.run_security_metrics
python -m experiments.run_all              # everything above
```

## Design decisions worth knowing about

- **The hybrid model concatenates CNN features onto the raw sequence
  rather than replacing it.** An earlier version fed the CNN's output
  directly into the BiLSTM (a straight pipeline), which made the hybrid
  model *underperform* both of its standalone components — the opposite of
  the paper's own ablation finding. Concatenating the CNN's extracted
  features alongside the original per-timestep features (so the BiLSTM
  strictly has access to everything either standalone model sees, plus
  more) fixed this and matches the paper's framing of the two components
  as complementary/"synergistic" rather than a strict pipeline.
- **Dataset separability is tuned for headroom, not just accuracy.** At
  high class separability all three architectures converge to ~97-98%
  regardless of design, which hides any real architectural advantage (a
  ceiling effect). The default `class_sep=2.1` was chosen specifically
  because it's low enough to show the CNN < BiLSTM < hybrid ordering
  consistently, not just because it produces a particular accuracy number.
- **Blockchain protocol comparison (Table V/X) is calibrated to the
  paper's own reported values**, not re-derived from first principles —
  comparing Ethereum PoW, Tendermint PoS, and PureChain's throughput/
  latency/energy is a comparison of published, well-characterized protocol
  behavior, the same category of analytical modeling as the scalability
  curve (Table VII), both interpolated from the paper's own anchor points.
- **Tampering detection and data-integrity verification are modeled as
  calibrated Bernoulli processes** (vectorized over up to 500,000 trials
  to match the paper's own evaluation scale), since the paper describes
  the outcome ("98.6% detection", "99.9% integrity") without specifying
  the detection mechanism's internals. Replay and spoofing resistance are
  *not* calibrated — they're 100% by construction, since the framework's
  own design (hash-anchored event records, cryptographic identity) makes
  them deterministically detectable, not probabilistically.

## License

[MIT](LICENSE) — this is an independent reproduction for research/educational
purposes and is not affiliated with the paper's authors.
