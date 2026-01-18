"""
Proxy pattern detection for EVM smart contracts.
Supports 9 different proxy patterns.
"""

import os
from dataclasses import dataclass, field
from typing import Any

from web3 import Web3
from web3.exceptions import Web3Exception

from .config import (
    EIP1967_IMPLEMENTATION_SLOT,
    EIP1967_ADMIN_SLOT,
    EIP1967_BEACON_SLOT,
    EIP1822_LOGIC_SLOT,
    ZEPPELIN_IMPLEMENTATION_SLOT,
    ZEPPELIN_ADMIN_SLOT,
    MINIMAL_PROXY_PATTERNS,
    SUPPORTED_CHAINS,
    DEFAULT_CHAIN,
)


@dataclass
class ProxyResult:
    """Result of proxy detection."""
    address: str
    is_proxy: bool
    proxy_type: str | None
    implementation: str | None
    admin: str | None
    beacon: str | None
    facets: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


# Proxy type constants
PROXY_TYPES = {
    "EIP1967_TRANSPARENT": "EIP-1967 Transparent Proxy",
    "EIP1967_BEACON": "EIP-1967 Beacon Proxy",
    "EIP1822_UUPS": "EIP-1822 UUPS Proxy",
    "ZEPPELIN_LEGACY": "ZeppelinOS Legacy Proxy",
    "EIP1167_MINIMAL": "EIP-1167 Minimal Proxy Clone",
    "GNOSIS_SAFE": "GnosisSafe Proxy",
    "DIAMOND_EIP2535": "Diamond Proxy (EIP-2535)",
    "EIP897_DELEGATE": "EIP-897 DelegateProxy",
    "CUSTOM": "Custom/Unknown Proxy",
}

ZERO_ADDRESS = "0x" + "0" * 40


class ProxyDetector:
    """Detects proxy patterns in EVM smart contracts."""

    def __init__(self, rpc_url: str | None = None, chain: str = DEFAULT_CHAIN):
        """Initialize the proxy detector.

        Args:
            rpc_url: RPC URL for the chain. Falls back to ETH_RPC_URL env var or chain default.
            chain: Chain name.

        Raises:
            ValueError: If chain is not supported and no RPC URL is provided.
        """
        chain_config = SUPPORTED_CHAINS.get(chain)
        url = rpc_url or os.environ.get("ETH_RPC_URL") or (chain_config.rpc_url if chain_config else None)

        if not url:
            supported = ", ".join(SUPPORTED_CHAINS.keys())
            raise ValueError(f"Unsupported chain: {chain}. Supported chains: {supported}")

        self.web3 = Web3(Web3.HTTPProvider(url))

    def _slot_to_address(self, value: str) -> str | None:
        """Convert storage value to address (last 20 bytes).

        Args:
            value: Hex string from storage.

        Returns:
            Checksum address or None if zero/empty.
        """
        if not value or value == "0x" or value == "0x0":
            return None

        # Pad to 66 chars (0x + 64 hex) and take last 40
        padded = value.replace("0x", "").zfill(64)[-40:]
        addr = "0x" + padded

        if addr.lower() == ZERO_ADDRESS:
            return None

        try:
            return Web3.to_checksum_address(addr)
        except Exception:
            return None

    async def _read_storage_slot(self, address: str, slot: str) -> str | None:
        """Read a storage slot from a contract.

        Args:
            address: Contract address.
            slot: Storage slot (hex string).

        Returns:
            Address stored at slot or None.
        """
        try:
            value = self.web3.eth.get_storage_at(address, slot)
            return self._slot_to_address(value.hex())
        except Exception:
            return None

    async def _get_bytecode(self, address: str) -> str:
        """Get deployed bytecode of a contract.

        Args:
            address: Contract address.

        Returns:
            Bytecode hex string.
        """
        try:
            code = self.web3.eth.get_code(address)
            return code.hex()
        except Exception:
            return "0x"

    async def _call_function(self, address: str, selector: str) -> str | None:
        """Call a view function and return address result.

        Args:
            address: Contract address.
            selector: 4-byte function selector (hex string).

        Returns:
            Address result or None.
        """
        try:
            result = self.web3.eth.call({
                "to": address,
                "data": selector,
            })
            return self._slot_to_address(result.hex())
        except Exception:
            return None

    async def _check_eip1967_transparent(self, address: str) -> dict[str, Any]:
        """Check for EIP-1967 Transparent Proxy pattern."""
        implementation = await self._read_storage_slot(address, EIP1967_IMPLEMENTATION_SLOT)
        admin = await self._read_storage_slot(address, EIP1967_ADMIN_SLOT)

        return {
            "is_proxy": implementation is not None,
            "implementation": implementation,
            "admin": admin,
        }

    async def _check_eip1967_beacon(self, address: str) -> dict[str, Any]:
        """Check for EIP-1967 Beacon Proxy pattern."""
        beacon = await self._read_storage_slot(address, EIP1967_BEACON_SLOT)

        if beacon:
            # Get implementation from beacon
            implementation = await self._call_function(beacon, "0x5c60da1b")
            return {"is_proxy": True, "implementation": implementation, "beacon": beacon}

        return {"is_proxy": False, "implementation": None, "beacon": None}

    async def _check_eip1822_uups(self, address: str) -> dict[str, Any]:
        """Check for EIP-1822 UUPS Proxy pattern."""
        implementation = await self._read_storage_slot(address, EIP1822_LOGIC_SLOT)
        return {"is_proxy": implementation is not None, "implementation": implementation}

    async def _check_zeppelin_legacy(self, address: str) -> dict[str, Any]:
        """Check for ZeppelinOS Legacy Proxy pattern."""
        implementation = await self._read_storage_slot(address, ZEPPELIN_IMPLEMENTATION_SLOT)
        admin = await self._read_storage_slot(address, ZEPPELIN_ADMIN_SLOT)

        return {
            "is_proxy": implementation is not None,
            "implementation": implementation,
            "admin": admin,
        }

    async def _check_minimal_proxy(self, address: str) -> dict[str, Any]:
        """Check for EIP-1167 Minimal Proxy Clone pattern."""
        bytecode = await self._get_bytecode(address)

        if not bytecode or bytecode == "0x":
            return {"is_proxy": False, "implementation": None}

        for pattern in MINIMAL_PROXY_PATTERNS:
            match = pattern.search(bytecode)
            if match:
                impl = "0x" + match.group(1)
                try:
                    return {
                        "is_proxy": True,
                        "implementation": Web3.to_checksum_address(impl),
                    }
                except Exception:
                    continue

        return {"is_proxy": False, "implementation": None}

    async def _check_gnosis_safe(self, address: str) -> dict[str, Any]:
        """Check for GnosisSafe Proxy pattern."""
        try:
            # GnosisSafe stores implementation at slot 0
            value = self.web3.eth.get_storage_at(address, 0)
            implementation = self._slot_to_address(value.hex())

            if not implementation:
                return {"is_proxy": False, "implementation": None}

            # Verify it's a GnosisSafe by checking for getOwners()
            result = self.web3.eth.call({
                "to": address,
                "data": "0xa0e67e2b",  # getOwners()
            })

            if result and len(result) > 2:
                return {"is_proxy": True, "implementation": implementation}

            return {"is_proxy": False, "implementation": None}
        except Exception:
            return {"is_proxy": False, "implementation": None}

    async def _check_diamond(self, address: str) -> dict[str, Any]:
        """Check for Diamond Proxy (EIP-2535) pattern."""
        try:
            result = self.web3.eth.call({
                "to": address,
                "data": "0x7a0ed627",  # facets()
            })

            if result and len(result) > 66:
                return {"is_proxy": True, "facets": []}

            return {"is_proxy": False, "facets": []}
        except Exception:
            return {"is_proxy": False, "facets": []}

    async def _check_eip897_delegate(self, address: str) -> dict[str, Any]:
        """Check for EIP-897 DelegateProxy pattern."""
        try:
            result = self.web3.eth.call({
                "to": address,
                "data": "0x4555d5c9",  # proxyType()
            })

            if result and len(result) >= 66:
                proxy_type = int(result.hex()[-64:], 16)
                if proxy_type in (1, 2):
                    implementation = await self._call_function(address, "0x5c60da1b")
                    return {"is_proxy": True, "implementation": implementation, "proxy_type": proxy_type}

            return {"is_proxy": False, "implementation": None, "proxy_type": None}
        except Exception:
            return {"is_proxy": False, "implementation": None, "proxy_type": None}

    async def _check_custom_proxy(self, address: str) -> dict[str, Any]:
        """Check for custom proxy patterns using common getters."""
        selectors = [
            "0x5c60da1b",  # implementation()
            "0xdc9cc645",  # getImplementation()
            "0xa619486e",  # masterCopy()
        ]

        for selector in selectors:
            implementation = await self._call_function(address, selector)
            if implementation:
                return {"is_proxy": True, "implementation": implementation}

        return {"is_proxy": False, "implementation": None}

    async def detect(self, address: str) -> ProxyResult:
        """Detect proxy pattern for a given contract address.

        Args:
            address: Contract address to analyze.

        Returns:
            ProxyResult with detection results.
        """
        checksum_address = Web3.to_checksum_address(address)

        result = ProxyResult(
            address=checksum_address,
            is_proxy=False,
            proxy_type=None,
            implementation=None,
            admin=None,
            beacon=None,
            facets=[],
            details={},
        )

        # Check if address has code
        bytecode = await self._get_bytecode(checksum_address)
        if not bytecode or bytecode == "0x":
            result.details["error"] = "No bytecode at address (EOA or empty)"
            return result

        # 1. Check EIP-1167 Minimal Proxy first (bytecode-based, fast)
        minimal = await self._check_minimal_proxy(checksum_address)
        if minimal["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["EIP1167_MINIMAL"]
            result.implementation = minimal["implementation"]
            return result

        # 2. Check EIP-1967 Transparent Proxy
        eip1967 = await self._check_eip1967_transparent(checksum_address)
        if eip1967["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["EIP1967_TRANSPARENT"]
            result.implementation = eip1967["implementation"]
            result.admin = eip1967["admin"]
            return result

        # 3. Check EIP-1967 Beacon Proxy
        beacon = await self._check_eip1967_beacon(checksum_address)
        if beacon["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["EIP1967_BEACON"]
            result.implementation = beacon["implementation"]
            result.beacon = beacon["beacon"]
            return result

        # 4. Check EIP-1822 UUPS
        uups = await self._check_eip1822_uups(checksum_address)
        if uups["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["EIP1822_UUPS"]
            result.implementation = uups["implementation"]
            return result

        # 5. Check ZeppelinOS Legacy
        zeppelin = await self._check_zeppelin_legacy(checksum_address)
        if zeppelin["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["ZEPPELIN_LEGACY"]
            result.implementation = zeppelin["implementation"]
            result.admin = zeppelin["admin"]
            return result

        # 6. Check GnosisSafe Proxy
        safe = await self._check_gnosis_safe(checksum_address)
        if safe["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["GNOSIS_SAFE"]
            result.implementation = safe["implementation"]
            return result

        # 7. Check Diamond (EIP-2535)
        diamond = await self._check_diamond(checksum_address)
        if diamond["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["DIAMOND_EIP2535"]
            result.facets = diamond["facets"]
            return result

        # 8. Check EIP-897 DelegateProxy
        eip897 = await self._check_eip897_delegate(checksum_address)
        if eip897["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["EIP897_DELEGATE"]
            result.implementation = eip897["implementation"]
            result.details["eip897_type"] = eip897["proxy_type"]
            return result

        # 9. Check custom proxy patterns
        custom = await self._check_custom_proxy(checksum_address)
        if custom["is_proxy"]:
            result.is_proxy = True
            result.proxy_type = PROXY_TYPES["CUSTOM"]
            result.implementation = custom["implementation"]
            return result

        return result

    async def get_implementation_chain(self, address: str, max_depth: int = 5) -> list[ProxyResult]:
        """Follow proxy chain to find all implementations.

        Args:
            address: Starting contract address.
            max_depth: Maximum depth to follow.

        Returns:
            List of ProxyResult for each level of the chain.
        """
        chain: list[ProxyResult] = []
        current = address
        visited: set[str] = set()

        for _ in range(max_depth):
            if current.lower() in visited:
                break
            visited.add(current.lower())

            result = await self.detect(current)
            chain.append(result)

            if not result.is_proxy or not result.implementation:
                break

            current = result.implementation

        return chain
