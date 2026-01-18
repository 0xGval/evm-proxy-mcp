"""
Configuration constants for EVM Proxy Intelligence.
Contains storage slots, function selectors, and chain configurations.
"""

import re
from dataclasses import dataclass


# =============================================================================
# EIP-1967 Storage Slots (standardized proxy slots)
# =============================================================================

# Implementation slot: keccak256("eip1967.proxy.implementation") - 1
EIP1967_IMPLEMENTATION_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"

# Admin slot: keccak256("eip1967.proxy.admin") - 1
EIP1967_ADMIN_SLOT = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"

# Beacon slot: keccak256("eip1967.proxy.beacon") - 1
EIP1967_BEACON_SLOT = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"


# =============================================================================
# EIP-1822 UUPS Storage Slot
# =============================================================================

# UUPS slot: keccak256("PROXIABLE")
EIP1822_LOGIC_SLOT = "0xc5f16f0fcc639fa48a6947836d9850f504798523bf8c9a3a87d5876cf622bcf7"


# =============================================================================
# ZeppelinOS Legacy Slots (pre-EIP-1967)
# =============================================================================

ZEPPELIN_IMPLEMENTATION_SLOT = "0x7050c9e0f4ca769c69bd3a8ef740bc37934f8e2c036e5a723fd8ee048ed3f8c3"

ZEPPELIN_ADMIN_SLOT = "0x10d6a54a4754c8869d6886b5f5d7fbfa5b4522237ea5c60d11bc4e7a1ff9390b"


# =============================================================================
# Function Selectors for Proxy Detection
# =============================================================================

PROXY_SELECTORS: dict[str, str] = {
    # EIP-897 DelegateProxy
    "0x4555d5c9": "proxyType()",
    "0x5c60da1b": "implementation()",

    # Common implementation getters
    "0xdc9cc645": "getImplementation()",
    "0xa619486e": "masterCopy()",  # GnosisSafe

    # Beacon proxy
    "0x59659e90": "beacon()",

    # Diamond (EIP-2535)
    "0x7a0ed627": "facets()",
    "0xcdffacc6": "facetAddress(bytes4)",

    # Admin functions
    "0xf851a440": "admin()",
    "0x3659cfe6": "upgradeTo(address)",
    "0x4f1ef286": "upgradeToAndCall(address,bytes)",
}


# =============================================================================
# EIP-1167 Minimal Proxy Bytecode Patterns
# =============================================================================

# Standard EIP-1167 clone pattern and Vyper minimal proxy
MINIMAL_PROXY_PATTERNS = [
    # Standard EIP-1167
    re.compile(r"363d3d373d3d3d363d73([a-fA-F0-9]{40})5af43d82803e903d91602b57fd5bf3", re.IGNORECASE),
    # Vyper minimal proxy
    re.compile(r"366000600037611000600036600073([a-fA-F0-9]{40})5af4602c57600080fd5b6110006000f3", re.IGNORECASE),
]


# =============================================================================
# Admin Function Keywords (for ABI analysis)
# =============================================================================

ADMIN_KEYWORDS = [
    "owner",
    "admin",
    "upgrade",
    "pause",
    "unpause",
    "mint",
    "burn",
    "blacklist",
    "whitelist",
    "role",
    "governor",
    "setfee",
    "withdraw",
    "transferownership",
    "renounce",
    "grant",
    "revoke",
    "setadmin",
    "initialize",
    "proxy",
    "implementation",
    "emergency",
    "kill",
    "destroy",
    "selfdestruct",
    "freeze",
    "lock",
    "unlock",
    "setminter",
    "setoperator",
    "setmanager",
    "setcontroller",
    "setvault",
    "settreasury",
    "setfeerecipient",
]


# Known admin function selectors
ADMIN_SELECTORS: dict[str, str] = {
    "0x8456cb59": "pause()",
    "0x3f4ba83a": "unpause()",
    "0x3659cfe6": "upgradeTo(address)",
    "0x4f1ef286": "upgradeToAndCall(address,bytes)",
    "0x40c10f19": "mint(address,uint256)",
    "0x42966c68": "burn(uint256)",
    "0x9dc29fac": "burn(address,uint256)",
    "0xf2fde38b": "transferOwnership(address)",
    "0x715018a6": "renounceOwnership()",
    "0x2f2ff15d": "grantRole(bytes32,address)",
    "0xd547741f": "revokeRole(bytes32,address)",
    "0x8129fc1c": "initialize()",
    "0xc4d66de8": "initialize(address)",
    "0x3ccfd60b": "withdraw()",
    "0x2e1a7d4d": "withdraw(uint256)",
    "0x51cff8d9": "withdraw(address)",
    "0x5c975abb": "paused()",
    "0x8da5cb5b": "owner()",
}


# =============================================================================
# Supported Chains (Etherscan API compatible)
# =============================================================================

@dataclass
class ChainConfig:
    """Configuration for a blockchain network."""
    name: str
    chain_id: int
    etherscan_url: str
    rpc_url: str
    explorer_url: str


SUPPORTED_CHAINS: dict[str, ChainConfig] = {
    "ethereum": ChainConfig(
        name="Ethereum Mainnet",
        chain_id=1,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://ethereum.publicnode.com",
        explorer_url="https://etherscan.io",
    ),
    "sepolia": ChainConfig(
        name="Sepolia Testnet",
        chain_id=11155111,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://ethereum-sepolia.publicnode.com",
        explorer_url="https://sepolia.etherscan.io",
    ),
    "polygon": ChainConfig(
        name="Polygon Mainnet",
        chain_id=137,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://polygon-bor.publicnode.com",
        explorer_url="https://polygonscan.com",
    ),
    "arbitrum": ChainConfig(
        name="Arbitrum One",
        chain_id=42161,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://arbitrum-one.publicnode.com",
        explorer_url="https://arbiscan.io",
    ),
    "optimism": ChainConfig(
        name="Optimism",
        chain_id=10,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://optimism.publicnode.com",
        explorer_url="https://optimistic.etherscan.io",
    ),
    "base": ChainConfig(
        name="Base",
        chain_id=8453,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://base.publicnode.com",
        explorer_url="https://basescan.org",
    ),
    "bsc": ChainConfig(
        name="BNB Smart Chain",
        chain_id=56,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://bsc.publicnode.com",
        explorer_url="https://bscscan.com",
    ),
    "avalanche": ChainConfig(
        name="Avalanche C-Chain",
        chain_id=43114,
        etherscan_url="https://api.etherscan.io/v2/api",
        rpc_url="https://avalanche-c-chain.publicnode.com",
        explorer_url="https://snowtrace.io",
    ),
}


DEFAULT_CHAIN = "ethereum"
REQUEST_TIMEOUT = 30  # seconds
MAX_RETRIES = 3
