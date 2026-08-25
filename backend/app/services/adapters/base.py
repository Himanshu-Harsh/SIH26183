"""
FR-04 Adapter Contract. Every chain adapter (real provider or fixture)
implements this interface so the trace engine is chain-agnostic.
Adapters are strictly read-only: no signing, no broadcasting.
"""
from abc import ABC, abstractmethod
from datetime import datetime


class ChainAdapter(ABC):
    chain: str
    source_name: str = "fixture"

    @abstractmethod
    def validate_address(self, address: str) -> bool: ...

    @abstractmethod
    def normalize_address(self, address: str) -> str: ...

    @abstractmethod
    def get_wallet_transactions(self, address: str) -> list[dict]: ...

    @abstractmethod
    def get_transaction(self, tx_hash: str) -> dict | None: ...

    @abstractmethod
    def get_transfers(self, tx_hash: str) -> list[dict]: ...

    @abstractmethod
    def get_block_timestamp(self, block_number: int) -> datetime: ...

    @abstractmethod
    def get_balance_snapshot(self, address: str) -> float: ...
