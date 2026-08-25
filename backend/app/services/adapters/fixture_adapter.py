import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from .base import ChainAdapter

DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "fixtures" / "demo_dataset.json"

with open(DATASET_PATH) as f:
    _DATA = json.load(f)

_BASE_TIME = datetime.utcnow() - timedelta(days=3)


class FixtureAdapter(ChainAdapter):
    """
    Local fixture / seeded dataset adapter — the guaranteed fallback tier of the
    FR-04 provider hierarchy (Primary -> Secondary -> Local fixture). Used
    directly in the offline demo so the system never fails on network access.
    """
    source_name = "fixture"

    def __init__(self, chain: str):
        self.chain = chain.upper()

    def validate_address(self, address: str) -> bool:
        return bool(address) and len(address) >= 4

    def normalize_address(self, address: str) -> str:
        return address.strip().lower() if self.chain != "TRON" else address.strip()

    def _wallet_key(self, address: str) -> str | None:
        for key in _DATA["wallets_seed"]:
            chain, addr = key.split(":", 1)
            if addr.lower() == address.lower():
                return key
        return None

    def get_wallet_transactions(self, address: str) -> list[dict]:
        """Traverses the fixture graph starting at `address`, following any
        transaction where the address appears as sender (outgoing trace)."""
        results = []
        for key, entry in _DATA["wallets_seed"].items():
            root_chain, root_addr = key.split(":", 1)
            for tx in entry["transactions"]:
                if tx["sender"].lower() == address.lower() or tx["receiver"].lower() == address.lower():
                    results.append(self._materialize_tx(tx))
        return results

    def get_all_transactions_for_root(self, root_key: str) -> list[dict]:
        entry = _DATA["wallets_seed"].get(root_key)
        if not entry:
            return []
        return [self._materialize_tx(tx) for tx in entry["transactions"]]

    def _materialize_tx(self, tx: dict) -> dict:
        ts = _BASE_TIME + timedelta(minutes=tx.get("block_offset_min", 0))
        return {
            "chain": tx.get("chain", self.chain),
            "tx_hash": tx["tx_hash"],
            "block_number": 1_000_000 + tx.get("block_offset_min", 0),
            "block_timestamp": ts,
            "sender": tx["sender"],
            "receiver": tx["receiver"],
            "amount": tx["amount"],
            "asset": tx["asset"],
            "fee": round(tx["amount"] * 0.001, 6),
            "hop": tx["hop"],
            "cross_chain_ref": tx.get("cross_chain_ref"),
            "source_adapter": self.source_name,
        }

    def get_transaction(self, tx_hash: str) -> dict | None:
        for entry in _DATA["wallets_seed"].values():
            for tx in entry["transactions"]:
                if tx["tx_hash"] == tx_hash:
                    return self._materialize_tx(tx)
        return None

    def get_transfers(self, tx_hash: str) -> list[dict]:
        tx = self.get_transaction(tx_hash)
        return [tx] if tx else []

    def get_block_timestamp(self, block_number: int) -> datetime:
        return _BASE_TIME + timedelta(minutes=block_number - 1_000_000)

    def get_balance_snapshot(self, address: str) -> float:
        return 0.0


def get_adapter(chain: str) -> FixtureAdapter:
    return FixtureAdapter(chain)


def known_labels() -> list[dict]:
    return _DATA["labels"]


def find_root_key(chain: str, address: str) -> str | None:
    target = f"{chain.upper()}:{address}"
    if target in _DATA["wallets_seed"]:
        return target
    for key in _DATA["wallets_seed"]:
        _, addr = key.split(":", 1)
        if addr.lower() == address.lower():
            return key
    return None
