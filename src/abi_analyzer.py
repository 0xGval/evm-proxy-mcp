"""
ABI analysis for smart contracts.
Categorizes functions, detects admin operations, and extracts security-relevant info.
"""

from dataclasses import dataclass, field
from typing import Any

from web3 import Web3

from .config import ADMIN_KEYWORDS, ADMIN_SELECTORS


@dataclass
class AbiInput:
    """ABI input/output parameter."""
    name: str
    type: str
    indexed: bool = False
    components: list["AbiInput"] = field(default_factory=list)


@dataclass
class FunctionInfo:
    """Information about a contract function."""
    name: str
    selector: str
    inputs: list[AbiInput]
    outputs: list[AbiInput]
    state_mutability: str
    is_admin: bool


@dataclass
class EventInfo:
    """Information about a contract event."""
    name: str
    topic: str
    inputs: list[AbiInput]
    anonymous: bool


@dataclass
class Summary:
    """Summary of ABI analysis."""
    total_functions: int
    read_functions: int
    write_functions: int
    payable_functions: int
    admin_functions: int
    events: int


@dataclass
class AbiAnalysis:
    """Complete ABI analysis result."""
    functions: dict[str, list[FunctionInfo]]
    events: list[EventInfo]
    admin_functions: list[FunctionInfo]
    constructor: dict[str, Any] | None
    fallback: dict[str, str] | None
    receive: dict[str, str] | None
    summary: Summary
    security_notes: list[str]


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


class AbiAnalyzer:
    """Analyzes contract ABIs for security-relevant information."""

    def __init__(self):
        """Initialize the ABI analyzer."""
        self.web3 = Web3()

    def _compute_selector(self, name: str, inputs: list[AbiInput]) -> str:
        """Compute 4-byte function selector.

        Args:
            name: Function name.
            inputs: List of function inputs.

        Returns:
            4-byte selector (0x + 8 hex chars).
        """
        input_types = ",".join(inp.type for inp in inputs)
        signature = f"{name}({input_types})"
        hash_value = self.web3.keccak(text=signature)
        return "0x" + hash_value.hex()[:8]

    def _compute_event_topic(self, name: str, inputs: list[AbiInput]) -> str:
        """Compute event topic hash.

        Args:
            name: Event name.
            inputs: List of event inputs.

        Returns:
            Full keccak256 hash.
        """
        input_types = ",".join(inp.type for inp in inputs)
        signature = f"{name}({input_types})"
        return self.web3.keccak(text=signature).hex()

    def _is_admin_function(self, name: str, selector: str) -> bool:
        """Check if function is an admin/privileged function.

        Args:
            name: Function name.
            selector: Function selector.

        Returns:
            True if function appears to be admin-only.
        """
        # Check known admin selectors
        if selector in ADMIN_SELECTORS:
            return True

        # Check for admin keywords in function name
        name_lower = name.lower()
        for keyword in ADMIN_KEYWORDS:
            if keyword in name_lower:
                return True

        return False

    def _categorize_function(self, state_mutability: str) -> str:
        """Categorize function by mutability.

        Args:
            state_mutability: Function's state mutability.

        Returns:
            Category: 'read', 'write', or 'payable'.
        """
        if state_mutability in ("view", "pure"):
            return "read"
        elif state_mutability == "payable":
            return "payable"
        return "write"

    def analyze(self, abi: list[dict[str, Any]]) -> AbiAnalysis:
        """Analyze a contract ABI.

        Args:
            abi: List of ABI items.

        Returns:
            Complete ABI analysis.
        """
        functions: dict[str, list[FunctionInfo]] = {
            "read": [],
            "write": [],
            "payable": [],
        }
        events: list[EventInfo] = []
        admin_functions: list[FunctionInfo] = []
        constructor: dict[str, Any] | None = None
        fallback: dict[str, str] | None = None
        receive: dict[str, str] | None = None

        for item in abi:
            item_type = item.get("type", "")

            if item_type == "function":
                name = item.get("name", "")
                raw_inputs = item.get("inputs", [])
                raw_outputs = item.get("outputs", [])
                state_mutability = item.get("stateMutability", "nonpayable")

                inputs = [_parse_abi_input(i) for i in raw_inputs]
                outputs = [_parse_abi_input(o) for o in raw_outputs]

                selector = self._compute_selector(name, inputs)
                category = self._categorize_function(state_mutability)
                is_admin = self._is_admin_function(name, selector)

                func_info = FunctionInfo(
                    name=name,
                    selector=selector,
                    inputs=inputs,
                    outputs=outputs,
                    state_mutability=state_mutability,
                    is_admin=is_admin,
                )

                functions[category].append(func_info)

                if is_admin:
                    admin_functions.append(func_info)

            elif item_type == "event":
                name = item.get("name", "")
                raw_inputs = item.get("inputs", [])
                inputs = [_parse_abi_input(i) for i in raw_inputs]
                topic = self._compute_event_topic(name, inputs)

                events.append(EventInfo(
                    name=name,
                    topic=topic,
                    inputs=inputs,
                    anonymous=item.get("anonymous", False),
                ))

            elif item_type == "constructor":
                raw_inputs = item.get("inputs", [])
                constructor = {
                    "inputs": [_parse_abi_input(i) for i in raw_inputs],
                    "state_mutability": item.get("stateMutability", "nonpayable"),
                }

            elif item_type == "fallback":
                fallback = {
                    "state_mutability": item.get("stateMutability", "nonpayable"),
                }

            elif item_type == "receive":
                receive = {
                    "state_mutability": "payable",
                }

        # Compute summary
        summary = Summary(
            read_functions=len(functions["read"]),
            write_functions=len(functions["write"]),
            payable_functions=len(functions["payable"]),
            total_functions=len(functions["read"]) + len(functions["write"]) + len(functions["payable"]),
            admin_functions=len(admin_functions),
            events=len(events),
        )

        # Generate security notes
        analysis = AbiAnalysis(
            functions=functions,
            events=events,
            admin_functions=admin_functions,
            constructor=constructor,
            fallback=fallback,
            receive=receive,
            summary=summary,
            security_notes=[],
        )
        analysis.security_notes = self._generate_security_notes(analysis)

        return analysis

    def _generate_security_notes(self, analysis: AbiAnalysis) -> list[str]:
        """Generate security notes based on analysis.

        Args:
            analysis: Complete ABI analysis.

        Returns:
            List of security notes.
        """
        notes: list[str] = []

        # Check for upgrade functions
        upgrade_funcs = [f for f in analysis.admin_functions if "upgrade" in f.name.lower()]
        if upgrade_funcs:
            notes.append(f"Contract has {len(upgrade_funcs)} upgrade function(s) - verify upgrade authority")

        # Check for pause/unpause
        pause_funcs = [
            f for f in analysis.admin_functions
            if "pause" in f.name.lower() or "unpause" in f.name.lower()
        ]
        if pause_funcs:
            notes.append("Contract can be paused - centralization risk")

        # Check for mint functions
        mint_funcs = [f for f in analysis.admin_functions if "mint" in f.name.lower()]
        if mint_funcs:
            notes.append(f"Contract has {len(mint_funcs)} mint function(s) - verify minting authority")

        # Check for burn functions
        burn_funcs = [f for f in analysis.admin_functions if "burn" in f.name.lower()]
        if burn_funcs:
            notes.append(f"Contract has {len(burn_funcs)} burn function(s)")

        # Check for ownership functions
        ownership_funcs = [
            f for f in analysis.admin_functions
            if "ownership" in f.name.lower() or "owner" in f.name.lower()
        ]
        if ownership_funcs:
            notes.append("Contract has ownership management functions")

        # Check for blacklist/whitelist
        list_funcs = [
            f for f in analysis.admin_functions
            if "blacklist" in f.name.lower() or "whitelist" in f.name.lower()
        ]
        if list_funcs:
            notes.append("Contract has blacklist/whitelist functionality - centralization risk")

        # Check for selfdestruct indicators
        destroy_keywords = ["destroy", "kill", "selfdestruct"]
        destroy_funcs = [
            f for f in analysis.admin_functions
            if any(k in f.name.lower() for k in destroy_keywords)
        ]
        if destroy_funcs:
            notes.append("WARNING: Contract may have self-destruct capability")

        # Check payable functions
        if analysis.summary.payable_functions > 0:
            notes.append(f"Contract has {analysis.summary.payable_functions} payable function(s)")

        # Check for receive/fallback
        if analysis.receive:
            notes.append("Contract can receive ETH via receive()")
        if analysis.fallback:
            notes.append(f"Contract has fallback function (stateMutability: {analysis.fallback['state_mutability']})")

        return notes

    def get_function_by_selector(self, abi: list[dict[str, Any]], selector: str) -> dict[str, Any] | None:
        """Find function in ABI by selector.

        Args:
            abi: List of ABI items.
            selector: 4-byte function selector.

        Returns:
            ABI item or None if not found.
        """
        normalized_selector = selector.lower()[:10]

        for item in abi:
            if item.get("type") != "function":
                continue

            name = item.get("name", "")
            raw_inputs = item.get("inputs", [])
            inputs = [_parse_abi_input(i) for i in raw_inputs]
            func_selector = self._compute_selector(name, inputs)

            if func_selector.lower() == normalized_selector:
                return item

        return None
