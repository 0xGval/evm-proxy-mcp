# Contributing to EVM Proxy MCP

Thank you for your interest in contributing to EVM Proxy MCP! This document provides guidelines and instructions for contributing.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment for everyone.

## How to Contribute

### Reporting Bugs

Before submitting a bug report:
1. Check existing issues to avoid duplicates
2. Use the latest version of the package
3. Collect relevant information (Python version, OS, error messages)

When submitting a bug report, include:
- A clear, descriptive title
- Steps to reproduce the issue
- Expected vs actual behavior
- Contract addresses if relevant (use testnets when possible)
- Error messages and stack traces

### Suggesting Features

Feature requests are welcome! Please:
1. Check existing issues and discussions first
2. Clearly describe the use case
3. Explain why this feature would be useful

### Pull Requests

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Make your changes
4. Add/update tests as needed
5. Run tests (`pytest`)
6. Commit with clear messages
7. Push and create a Pull Request

## Development Setup

### Prerequisites

- Python 3.11 or higher
- Git

### Installation

```bash
# Clone your fork
git clone https://github.com/YOUR_USERNAME/evm-proxy-mcp.git
cd evm-proxy-mcp

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install with dev dependencies
pip install -e ".[dev]"
```

### Environment Variables

Create a `.env` file for development:

```bash
ETHERSCAN_API_KEY=your_api_key_here
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test file
pytest tests/test_abi_analyzer.py

# Run with verbose output
pytest -v
```

## Code Style

### General Guidelines

- Follow PEP 8 style guide
- Use type hints for all function parameters and return types
- Write docstrings for all public functions and classes
- Keep functions focused and single-purpose
- Maximum line length: 100 characters

### Docstring Format

Use Google-style docstrings:

```python
def detect_proxy(address: str, chain: str = "ethereum") -> ProxyResult:
    """Detect proxy pattern for a contract.

    Args:
        address: Contract address (0x...).
        chain: Chain name (default: ethereum).

    Returns:
        ProxyResult with detection results.

    Raises:
        ValueError: If address is invalid.
    """
```

### Commit Messages

Use clear, descriptive commit messages:

- `feat: add support for Diamond proxy detection`
- `fix: handle empty bytecode in minimal proxy check`
- `docs: update README with new installation method`
- `test: add tests for ABI analyzer`
- `refactor: simplify storage slot reading logic`

## Project Structure

```
evm-proxy-mcp/
├── src/
│   ├── __init__.py        # Package metadata
│   ├── server.py          # MCP server entry point
│   ├── config.py          # Configuration and constants
│   ├── client.py          # Etherscan API client
│   ├── proxy_detector.py  # Proxy pattern detection
│   └── abi_analyzer.py    # ABI security analysis
├── tests/
│   ├── conftest.py        # Pytest fixtures
│   ├── test_config.py
│   ├── test_client.py
│   ├── test_proxy_detector.py
│   └── test_abi_analyzer.py
├── pyproject.toml         # Package configuration
├── README.md
├── CONTRIBUTING.md
└── LICENSE
```

## Adding New Features

### Adding a New Proxy Pattern

1. Add storage slots/selectors to `config.py`
2. Create detection method in `proxy_detector.py`
3. Add to the detection chain in `detect()` method
4. Add proxy type constant to `PROXY_TYPES`
5. Write tests in `test_proxy_detector.py`
6. Update README documentation

### Adding a New Chain

1. Add `ChainConfig` entry to `SUPPORTED_CHAINS` in `config.py`
2. Include: name, chain_id, etherscan_url, rpc_url, explorer_url
3. Add tests to verify configuration
4. Update README supported chains table

### Adding Admin Function Detection

1. Add keyword to `ADMIN_KEYWORDS` in `config.py`
2. Or add selector to `ADMIN_SELECTORS` for known functions
3. Update security note generation if needed
4. Add tests for new detection

## Testing Guidelines

- Write tests for all new functionality
- Use fixtures for common test data
- Mock external API calls in unit tests
- Include both positive and negative test cases
- Test edge cases and error conditions

## Questions?

If you have questions about contributing, feel free to:
- Open a GitHub issue
- Start a discussion in the repository

Thank you for contributing!
