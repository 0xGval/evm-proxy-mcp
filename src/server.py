"""
EVM Proxy Intelligence MCP Server

A Model Context Protocol server for advanced EVM smart contract analysis.
Provides tools for proxy detection, implementation resolution, and admin function identification.
"""

import asyncio
import json
import os
from dataclasses import asdict
from typing import Any

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import EtherscanClient
from .proxy_detector import ProxyDetector
from .abi_analyzer import AbiAnalyzer
from .config import SUPPORTED_CHAINS, DEFAULT_CHAIN

# Load environment variables
load_dotenv()

# Initialize MCP Server
server = Server("evm-proxy-mcp")


def _serialize(obj: Any) -> Any:
    """Serialize dataclass objects to dicts for JSON output."""
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    elif isinstance(obj, list):
        return [_serialize(i) for i in obj]
    elif isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    return obj


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools."""
    chains_list = ", ".join(SUPPORTED_CHAINS.keys())

    return [
        Tool(
            name="detect_proxy",
            description=f"""Detect proxy pattern for an EVM smart contract.

Supports 9 proxy patterns:
- EIP-1967 Transparent Proxy
- EIP-1967 Beacon Proxy
- EIP-1822 UUPS Proxy
- ZeppelinOS Legacy Proxy
- EIP-1167 Minimal Proxy Clone
- GnosisSafe Proxy
- Diamond Proxy (EIP-2535)
- EIP-897 DelegateProxy
- Custom/Unknown Proxy

Returns proxy type, implementation address, admin address (if applicable).""",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Contract address (0x...)",
                    },
                    "chain": {
                        "type": "string",
                        "description": f"Chain name. Supported: {chains_list}",
                        "default": DEFAULT_CHAIN,
                    },
                    "follow_chain": {
                        "type": "boolean",
                        "description": "Follow proxy chain to find nested implementations",
                        "default": False,
                    },
                },
                "required": ["address"],
            },
        ),
        Tool(
            name="get_contract_source",
            description="""Fetch verified source code for a smart contract.

If the contract is a proxy, automatically fetches the implementation source code as well.

Returns contract name, source code, ABI, compiler version, and optimization settings.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Contract address (0x...)",
                    },
                    "chain": {
                        "type": "string",
                        "description": f"Chain name. Supported: {chains_list}",
                        "default": DEFAULT_CHAIN,
                    },
                    "resolve_proxy": {
                        "type": "boolean",
                        "description": "If proxy, also fetch implementation source",
                        "default": True,
                    },
                },
                "required": ["address"],
            },
        ),
        Tool(
            name="analyze_abi",
            description="""Analyze contract ABI for security-relevant information.

Categorizes functions (read/write/payable), detects admin functions,
extracts events, and generates security notes.

Detects:
- Upgrade functions
- Pause/unpause capabilities
- Mint/burn functions
- Ownership management
- Blacklist/whitelist
- Self-destruct capability""",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Contract address (0x...)",
                    },
                    "chain": {
                        "type": "string",
                        "description": f"Chain name. Supported: {chains_list}",
                        "default": DEFAULT_CHAIN,
                    },
                    "include_full_abi": {
                        "type": "boolean",
                        "description": "Include full function list in response",
                        "default": False,
                    },
                },
                "required": ["address"],
            },
        ),
        Tool(
            name="get_contract_creation",
            description="""Get contract deployer address and creation transaction.

Useful for investigating who deployed a contract and when.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Contract address (0x...)",
                    },
                    "chain": {
                        "type": "string",
                        "description": f"Chain name. Supported: {chains_list}",
                        "default": DEFAULT_CHAIN,
                    },
                },
                "required": ["address"],
            },
        ),
        Tool(
            name="full_analysis",
            description="""Perform comprehensive contract analysis.

Combines:
- Proxy detection
- Source code fetching
- ABI analysis
- Deployer information

Best for getting a complete picture of a contract's architecture and security posture.""",
            inputSchema={
                "type": "object",
                "properties": {
                    "address": {
                        "type": "string",
                        "description": "Contract address (0x...)",
                    },
                    "chain": {
                        "type": "string",
                        "description": f"Chain name. Supported: {chains_list}",
                        "default": DEFAULT_CHAIN,
                    },
                },
                "required": ["address"],
            },
        ),
        Tool(
            name="list_chains",
            description="List all supported blockchain networks with their chain IDs.",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "detect_proxy":
            address = arguments.get("address", "")
            chain = arguments.get("chain", DEFAULT_CHAIN)
            follow_chain = arguments.get("follow_chain", False)

            chain_config = SUPPORTED_CHAINS.get(chain)
            if not chain_config:
                raise ValueError(f"Unsupported chain: {chain}")

            detector = ProxyDetector(chain_config.rpc_url, chain)

            if follow_chain:
                result = await detector.get_implementation_chain(address)
                output = [_serialize(r) for r in result]
            else:
                result = await detector.detect(address)
                output = _serialize(result)

            return [TextContent(type="text", text=json.dumps(output, indent=2))]

        elif name == "get_contract_source":
            address = arguments.get("address", "")
            chain = arguments.get("chain", DEFAULT_CHAIN)
            resolve_proxy = arguments.get("resolve_proxy", True)

            client = EtherscanClient(os.environ.get("ETHERSCAN_API_KEY"), chain)
            result: dict[str, Any] = {"address": address, "chain": chain}

            # Fetch main contract source
            source = await client.get_contract_source(address)
            result["contract"] = _serialize(source)

            # If proxy and resolve_proxy, fetch implementation
            if resolve_proxy and source.verified:
                chain_config = SUPPORTED_CHAINS.get(chain)
                if chain_config:
                    detector = ProxyDetector(chain_config.rpc_url, chain)
                    proxy_info = await detector.detect(address)

                    if proxy_info.is_proxy and proxy_info.implementation:
                        result["proxyInfo"] = _serialize(proxy_info)
                        impl_source = await client.get_contract_source(proxy_info.implementation)
                        result["implementation"] = _serialize(impl_source)

            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "analyze_abi":
            address = arguments.get("address", "")
            chain = arguments.get("chain", DEFAULT_CHAIN)
            include_full = arguments.get("include_full_abi", False)

            client = EtherscanClient(os.environ.get("ETHERSCAN_API_KEY"), chain)
            analyzer = AbiAnalyzer()
            result: dict[str, Any] = {"address": address, "chain": chain}

            abi = await client.get_contract_abi(address)

            if not abi:
                result["error"] = "Could not fetch ABI (contract may not be verified)"
            else:
                analysis = analyzer.analyze(abi)

                if not include_full:
                    result["summary"] = _serialize(analysis.summary)
                    result["adminFunctions"] = [
                        {"name": f.name, "selector": f.selector}
                        for f in analysis.admin_functions
                    ]
                    result["securityNotes"] = analysis.security_notes
                    result["hasConstructor"] = analysis.constructor is not None
                    result["hasFallback"] = analysis.fallback is not None
                    result["hasReceive"] = analysis.receive is not None
                else:
                    result["analysis"] = _serialize(analysis)

            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "get_contract_creation":
            address = arguments.get("address", "")
            chain = arguments.get("chain", DEFAULT_CHAIN)

            client = EtherscanClient(os.environ.get("ETHERSCAN_API_KEY"), chain)
            creation = await client.get_contract_creation(address)

            result: dict[str, Any] = {
                "address": address,
                "chain": chain,
                "deployer": creation.deployer,
                "creationTx": creation.creation_tx,
            }

            # Add explorer URLs
            if creation.creation_tx:
                result["txUrl"] = client.get_explorer_url("tx", creation.creation_tx)
                result["deployerUrl"] = client.get_explorer_url("address", creation.deployer)

            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "full_analysis":
            address = arguments.get("address", "")
            chain = arguments.get("chain", DEFAULT_CHAIN)

            client = EtherscanClient(os.environ.get("ETHERSCAN_API_KEY"), chain)
            analyzer = AbiAnalyzer()
            chain_config = SUPPORTED_CHAINS.get(chain)

            if not chain_config:
                raise ValueError(f"Unsupported chain: {chain}")

            detector = ProxyDetector(chain_config.rpc_url, chain)

            result: dict[str, Any] = {"address": address, "chain": chain}

            # 1. Proxy detection
            proxy_info = await detector.detect(address)
            result["proxy"] = {
                "isProxy": proxy_info.is_proxy,
                "type": proxy_info.proxy_type,
                "implementation": proxy_info.implementation,
                "admin": proxy_info.admin,
            }

            # 2. Contract source
            source = await client.get_contract_source(address)
            result["contract"] = {
                "verified": source.verified,
                "name": source.contract_name,
                "compiler": source.compiler_version,
                "optimization": source.optimization_used,
            }

            # 3. Implementation source (if proxy)
            if proxy_info.is_proxy and proxy_info.implementation:
                impl_source = await client.get_contract_source(proxy_info.implementation)
                result["implementation"] = {
                    "address": proxy_info.implementation,
                    "verified": impl_source.verified,
                    "name": impl_source.contract_name,
                    "compiler": impl_source.compiler_version,
                }

            # 4. ABI analysis (use implementation ABI if proxy)
            abi_address = proxy_info.implementation if proxy_info.is_proxy and proxy_info.implementation else address
            abi = await client.get_contract_abi(abi_address)

            if abi:
                analysis = analyzer.analyze(abi)
                result["abiAnalysis"] = {
                    "summary": _serialize(analysis.summary),
                    "adminFunctions": [
                        {"name": f.name, "selector": f.selector}
                        for f in analysis.admin_functions
                    ],
                    "securityNotes": analysis.security_notes,
                }

            # 5. Deployer info
            creation = await client.get_contract_creation(address)
            result["deployment"] = {
                "deployer": creation.deployer,
                "txHash": creation.creation_tx,
            }

            return [TextContent(type="text", text=json.dumps(result, indent=2))]

        elif name == "list_chains":
            chains = {
                key: {"name": config.name, "chainId": config.chain_id}
                for key, config in SUPPORTED_CHAINS.items()
            }
            return [TextContent(type="text", text=json.dumps(chains, indent=2))]

        else:
            raise ValueError(f"Unknown tool: {name}")

    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}, indent=2))]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(main())
