"""
Etherscan API client for fetching contract data.
Supports multiple EVM chains via Etherscan-compatible APIs.
"""

import asyncio
import json
import os
from dataclasses import dataclass, field
from typing import Any

import httpx

from .config import SUPPORTED_CHAINS, DEFAULT_CHAIN, REQUEST_TIMEOUT, MAX_RETRIES


@dataclass
class AbiInput:
    """ABI input/output parameter."""
    name: str
    type: str
    indexed: bool = False
    components: list["AbiInput"] = field(default_factory=list)


@dataclass
class AbiItem:
    """ABI item (function, event, constructor, etc.)."""
    type: str
    name: str = ""
    inputs: list[AbiInput] = field(default_factory=list)
    outputs: list[AbiInput] = field(default_factory=list)
    state_mutability: str = "nonpayable"
    anonymous: bool = False


@dataclass
class ContractSource:
    """Contract source code information."""
    verified: bool
    address: str
    contract_name: str = ""
    compiler_version: str = ""
    optimization_used: bool = False
    optimization_runs: int = 0
    abi: list[dict[str, Any]] = field(default_factory=list)
    sources: dict[str, dict[str, str]] = field(default_factory=dict)
    license: str = ""
    proxy: bool = False
    implementation: str = ""
    message: str = ""


@dataclass
class ContractCreation:
    """Contract creation information."""
    deployer: str
    creation_tx: str


def _parse_abi_input(data: dict[str, Any]) -> AbiInput:
    """Parse an ABI input from raw dict."""
    components = []
    if "components" in data:
        components = [_parse_abi_input(c) for c in data.get("components", [])]

    return AbiInput(
        name=data.get("name", ""),
        type=data.get("type", ""),
        indexed=data.get("indexed", False),
        components=components,
    )


def _parse_abi_item(data: dict[str, Any]) -> AbiItem:
    """Parse an ABI item from raw dict."""
    inputs = [_parse_abi_input(i) for i in data.get("inputs", [])]
    outputs = [_parse_abi_input(o) for o in data.get("outputs", [])]

    return AbiItem(
        type=data.get("type", ""),
        name=data.get("name", ""),
        inputs=inputs,
        outputs=outputs,
        state_mutability=data.get("stateMutability", "nonpayable"),
        anonymous=data.get("anonymous", False),
    )


class EtherscanClient:
    """Async Etherscan API client."""

    def __init__(self, api_key: str | None = None, chain: str = DEFAULT_CHAIN):
        """Initialize the Etherscan client.

        Args:
            api_key: Etherscan API key. Falls back to ETHERSCAN_API_KEY env var.
            chain: Chain name (e.g., 'ethereum', 'polygon').
        """
        self.api_key = api_key or os.environ.get("ETHERSCAN_API_KEY", "")
        self.chain = chain

        if chain not in SUPPORTED_CHAINS:
            supported = ", ".join(SUPPORTED_CHAINS.keys())
            raise ValueError(f"Unsupported chain: {chain}. Supported: {supported}")

        self.base_url = SUPPORTED_CHAINS[chain].etherscan_url
        self.rpc_url = SUPPORTED_CHAINS[chain].rpc_url
        self.explorer_url = SUPPORTED_CHAINS[chain].explorer_url

    async def _request(self, params: dict[str, str]) -> dict[str, Any] | None:
        """Make an API request with retry logic.

        Args:
            params: Query parameters for the request.

        Returns:
            Response data or None on failure.
        """
        if self.api_key:
            params["apikey"] = self.api_key

        # Add chainid for Etherscan API v2
        params["chainid"] = str(SUPPORTED_CHAINS[self.chain].chain_id)

        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            for attempt in range(MAX_RETRIES):
                try:
                    response = await client.get(self.base_url, params=params)
                    data = response.json()

                    if data.get("status") == "1" or data.get("message") == "OK":
                        return data

                    # Rate limited
                    result = str(data.get("result", ""))
                    if "Max rate limit reached" in result:
                        await asyncio.sleep(1 * (attempt + 1))
                        continue

                    return data

                except Exception:
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(1)
                        continue
                    raise

        return None

    async def get_contract_source(self, address: str) -> ContractSource:
        """Fetch verified contract source code.

        Args:
            address: Contract address.

        Returns:
            ContractSource with source code details.
        """
        data = await self._request({
            "module": "contract",
            "action": "getsourcecode",
            "address": address,
        })

        if not data or data.get("status") != "1" or not data.get("result"):
            return ContractSource(
                verified=False,
                address=address,
                message="Failed to fetch contract",
            )

        result = data["result"][0]

        # Check if verified
        if not result.get("SourceCode") or result.get("ABI") == "Contract source code not verified":
            return ContractSource(
                verified=False,
                address=address,
                message="Contract source code not verified",
            )

        # Parse ABI
        abi: list[dict[str, Any]] = []
        try:
            abi = json.loads(result.get("ABI", "[]"))
        except json.JSONDecodeError:
            abi = []

        # Parse source code (handle multi-file format)
        sources: dict[str, dict[str, str]] = {}
        source_code = result.get("SourceCode", "")

        if source_code.startswith("{{"):
            try:
                source_code = source_code[1:-1]
                source_data = json.loads(source_code)
                sources = source_data.get("sources", {})
            except json.JSONDecodeError:
                sources = {"main.sol": {"content": source_code}}
        elif source_code.startswith("{"):
            try:
                source_data = json.loads(source_code)
                sources = source_data.get("sources", {"main.sol": {"content": source_code}})
            except json.JSONDecodeError:
                sources = {"main.sol": {"content": source_code}}
        else:
            sources = {"main.sol": {"content": source_code}}

        return ContractSource(
            verified=True,
            address=address,
            contract_name=result.get("ContractName", "Unknown"),
            compiler_version=result.get("CompilerVersion", ""),
            optimization_used=result.get("OptimizationUsed") == "1",
            optimization_runs=int(result.get("Runs", "0")),
            abi=abi,
            sources=sources,
            license=result.get("LicenseType", ""),
            proxy=result.get("Proxy") == "1",
            implementation=result.get("Implementation", ""),
        )

    async def get_contract_abi(self, address: str) -> list[dict[str, Any]]:
        """Fetch contract ABI only.

        Args:
            address: Contract address.

        Returns:
            List of ABI items.
        """
        data = await self._request({
            "module": "contract",
            "action": "getabi",
            "address": address,
        })

        if data and data.get("status") == "1" and data.get("result"):
            try:
                return json.loads(data["result"])
            except json.JSONDecodeError:
                return []

        return []

    async def get_contract_creation(self, address: str) -> ContractCreation:
        """Get contract deployer and creation transaction.

        Args:
            address: Contract address.

        Returns:
            ContractCreation with deployer info.
        """
        data = await self._request({
            "module": "contract",
            "action": "getcontractcreation",
            "contractaddresses": address,
        })

        if data and data.get("status") == "1" and data.get("result"):
            result = data["result"][0]
            return ContractCreation(
                deployer=result.get("contractCreator", ""),
                creation_tx=result.get("txHash", ""),
            )

        return ContractCreation(deployer="", creation_tx="")

    def get_explorer_url(self, url_type: str, hash_value: str) -> str:
        """Get explorer URL for address or transaction.

        Args:
            url_type: Either 'address' or 'tx'.
            hash_value: Address or transaction hash.

        Returns:
            Explorer URL.
        """
        return f"{self.explorer_url}/{url_type}/{hash_value}"

    def get_rpc_url(self) -> str:
        """Get the RPC URL for the current chain.

        Returns:
            RPC URL string.
        """
        return self.rpc_url
