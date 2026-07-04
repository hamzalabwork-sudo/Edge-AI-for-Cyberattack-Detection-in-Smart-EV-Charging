"""Real on-chain integration via purechainlib (pip install purechainlib).

Mirrors this lab's Blockchain-as-Enforcer/PureChainTrustLedger pattern, but
anchors this paper's data model instead: a detected security event
E = {y, ts, n_i, h(X)} (Sec. III-A) plus the real PoA^2 association-weighted
consensus vote (Eq. 3-4) that approved or rejected committing it.

Usage:
    from security_ledger_client import PureChainSecurityLedger
    ledger = PureChainSecurityLedger()
    await ledger.connect_fresh_account()   # generates a new throwaway keypair locally
    await ledger.deploy()
    await ledger.record_security_event(event_id=1, attack_class=1, edge_node_id=0,
                                        feature_hash=b"...", committed=True,
                                        weighted_yes=4.1, total_weight=4.6)
"""
from __future__ import annotations

from pathlib import Path

CONTRACT_PATH = Path(__file__).parent / "contracts" / "SecurityEventLedger.sol"


class PureChainSecurityLedger:
    def __init__(self, network: str = "testnet"):
        from purechainlib import PureChain  # deferred import: optional dependency

        self.pc = PureChain(network)
        self.contract = None

    async def connect_fresh_account(self) -> dict:
        """Generates a new local throwaway keypair (no funds needed -- PureChain
        testnet transactions are zero-gas) and connects it as the signer."""
        account = self.pc.account()
        self.pc.connect(account["privateKey"])
        return {"address": account["address"]}  # never return/log the private key

    async def connect_with_key(self, private_key: str) -> None:
        """Connects with a caller-supplied key. Read it from an environment
        variable or local untracked file -- never hardcode or log it."""
        self.pc.connect(private_key)

    async def deploy(self) -> str:
        source = CONTRACT_PATH.read_text()
        factory = await self.pc.contract(source)
        self.contract = await factory.deploy()
        return self.contract.address

    async def record_security_event(
        self,
        event_id: int,
        attack_class: int,
        edge_node_id: int,
        feature_hash: bytes,
        committed: bool,
        weighted_yes: float,
        total_weight: float,
    ) -> dict:
        if self.contract is None:
            raise RuntimeError("Call deploy() (or attach to an existing address) first")
        return await self.pc.execute(
            self.contract, "recordSecurityEvent",
            event_id, attack_class, edge_node_id, feature_hash,
            committed, round_half_up(weighted_yes * 1e4), round_half_up(total_weight * 1e4),
        )

    async def get_event(self, event_id: int) -> dict:
        if self.contract is None:
            raise RuntimeError("Call deploy() (or attach to an existing address) first")
        return await self.pc.call(self.contract, "getEvent", event_id)


def round_half_up(x: float) -> int:
    return int(x + 0.5) if x >= 0 else -int(-x + 0.5)
