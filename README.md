<p align="center">
  <img src="docs/project-icon.svg" alt="PureChainShield for Smart EV Charging" width="120">
</p>

<p align="center">
  <a href="docs/RESEARCH.md"><img src="https://img.shields.io/badge/Research-Guide-2463C5.svg" alt="Research Guide"></a>
  <a href="evshield/"><img src="https://img.shields.io/badge/Source-Code-0B806F.svg" alt="Source Code"></a>
  <a href="experiments/"><img src="https://img.shields.io/badge/Run-Experiments-7247B5.svg" alt="Run Experiments"></a>
  <a href="results/"><img src="https://img.shields.io/badge/Study-Results-AC521E.svg" alt="Study Results"></a>
</p>

# PureChainShield for Smart EV Charging

> Independent reproduction of *Blockchain-Driven Edge AI for Cyberattack Detection in Smart EV Charging* by Baek, Jang, Ahakonye, Lee and Kim.
>
> **PureChainShield** separates the time it takes to detect an event from the time it takes to record it. The charging station can respond locally while validators decide whether to commit the event to PureChain.
>
> - 🔌 **Edge detection** combines a 1D convolutional network with a bidirectional LSTM to classify six types of activity.
> - 🗳️ **Consensus** weights each validator's vote by uptime, validation history and peer endorsements.
> - 📋 **Verification** compares recorded events with decisions read back from the testnet.

## 📦 What's included

- [x] [Edge models and consensus logic](evshield/)
- [x] [Local experiments](experiments/) and [saved charts and tables](results/)
- [x] [PureChain testnet integration](On-Chain%20Real%20world%20Deployment/) and event ledger

[Full research guide](docs/RESEARCH.md)

## 🚀 Quick start

<details>
<summary>Clone the repository</summary>

```bash
git clone https://github.com/hamzalabwork-sudo/Edge-AI-for-Cyberattack-Detection-in-Smart-EV-Charging.git
cd Edge-AI-for-Cyberattack-Detection-in-Smart-EV-Charging
```

</details>

From the repository root, run the architecture comparison with Python 3.10 or newer. It uses synthetic charging sequences, runs on a CPU and needs no blockchain connection.

```bash
python -m pip install -r requirements.txt
python -m experiments.run_ablation
```

The [architecture comparison](results/ablation_chart.png) shows the hybrid model outperforming both individual components. The generator was tuned to reproduce that ordering. Accuracy on real charging traffic remains an open question for this reproduction.

## 📊 Testnet results

| Experiment | Recorded outcome | Read-back mismatches |
|---|---|---:|
| Hybrid detector with seven validators | 28 of 30 detections committed | 0 |
| Benign operation with seven honest validators | 72 of 72 rounds committed | 0 |

In the first run, the detector correctly classified 93.3% of the synthetic examples. The experiment used ground-truth labels to determine event validity. In the second run, every validator's association score stayed above 0.91.

The testnet measurements cover the ledger integration. Protocol comparisons for throughput, latency and energy use published values. The [network resilience chart](results/network_resilience_chart.png) comes from the local simulation.

## 📜 License

The independent reproduction is available under the [MIT License](LICENSE).

## 📬 Contact

For questions about the study or its implementation, [open an issue](https://github.com/hamzalabwork-sudo/Edge-AI-for-Cyberattack-Detection-in-Smart-EV-Charging/issues).
