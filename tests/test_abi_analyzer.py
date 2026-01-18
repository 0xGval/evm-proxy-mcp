"""Tests for ABI analyzer module."""

import pytest

from src.abi_analyzer import AbiAnalyzer, AbiAnalysis, FunctionInfo, EventInfo, Summary


class TestAbiAnalyzer:
    """Tests for ABI analyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create an ABI analyzer instance."""
        return AbiAnalyzer()

    def test_analyzer_initialization(self, analyzer):
        """Analyzer should initialize correctly."""
        assert analyzer is not None
        assert analyzer.web3 is not None

    def test_analyze_empty_abi(self, analyzer):
        """Analyzing empty ABI should return empty analysis."""
        result = analyzer.analyze([])
        assert isinstance(result, AbiAnalysis)
        assert result.summary.total_functions == 0
        assert result.summary.events == 0
        assert len(result.admin_functions) == 0

    def test_analyze_sample_abi(self, analyzer, sample_abi):
        """Analyzing sample ABI should categorize functions correctly."""
        result = analyzer.analyze(sample_abi)

        assert result.summary.total_functions == 4
        assert result.summary.read_functions == 1  # balanceOf
        assert result.summary.write_functions == 3  # transfer, pause, mint
        assert result.summary.events == 1  # Transfer

    def test_detect_admin_functions(self, analyzer, sample_abi):
        """Admin functions should be detected correctly."""
        result = analyzer.analyze(sample_abi)

        admin_names = [f.name for f in result.admin_functions]
        assert "pause" in admin_names
        assert "mint" in admin_names
        assert "transfer" not in admin_names
        assert "balanceOf" not in admin_names

    def test_compute_selector(self, analyzer):
        """Function selectors should be computed correctly."""
        from src.abi_analyzer import AbiInput

        # transfer(address,uint256) selector is 0xa9059cbb
        inputs = [
            AbiInput(name="to", type="address"),
            AbiInput(name="amount", type="uint256"),
        ]
        selector = analyzer._compute_selector("transfer", inputs)
        assert selector == "0xa9059cbb"

    def test_security_notes_for_pause(self, analyzer):
        """Pause functions should generate security notes."""
        abi = [
            {
                "type": "function",
                "name": "pause",
                "inputs": [],
                "outputs": [],
                "stateMutability": "nonpayable",
            }
        ]
        result = analyzer.analyze(abi)

        assert any("pause" in note.lower() for note in result.security_notes)

    def test_security_notes_for_mint(self, analyzer):
        """Mint functions should generate security notes."""
        abi = [
            {
                "type": "function",
                "name": "mint",
                "inputs": [
                    {"name": "to", "type": "address"},
                    {"name": "amount", "type": "uint256"},
                ],
                "outputs": [],
                "stateMutability": "nonpayable",
            }
        ]
        result = analyzer.analyze(abi)

        assert any("mint" in note.lower() for note in result.security_notes)

    def test_categorize_view_function(self, analyzer):
        """View functions should be categorized as read."""
        category = analyzer._categorize_function("view")
        assert category == "read"

    def test_categorize_pure_function(self, analyzer):
        """Pure functions should be categorized as read."""
        category = analyzer._categorize_function("pure")
        assert category == "read"

    def test_categorize_payable_function(self, analyzer):
        """Payable functions should be categorized as payable."""
        category = analyzer._categorize_function("payable")
        assert category == "payable"

    def test_categorize_nonpayable_function(self, analyzer):
        """Nonpayable functions should be categorized as write."""
        category = analyzer._categorize_function("nonpayable")
        assert category == "write"

    def test_fallback_detection(self, analyzer):
        """Fallback function should be detected."""
        abi = [
            {
                "type": "fallback",
                "stateMutability": "payable",
            }
        ]
        result = analyzer.analyze(abi)

        assert result.fallback is not None
        assert result.fallback["state_mutability"] == "payable"

    def test_receive_detection(self, analyzer):
        """Receive function should be detected."""
        abi = [
            {
                "type": "receive",
                "stateMutability": "payable",
            }
        ]
        result = analyzer.analyze(abi)

        assert result.receive is not None

    def test_constructor_detection(self, analyzer):
        """Constructor should be detected."""
        abi = [
            {
                "type": "constructor",
                "inputs": [{"name": "owner", "type": "address"}],
                "stateMutability": "nonpayable",
            }
        ]
        result = analyzer.analyze(abi)

        assert result.constructor is not None
        assert len(result.constructor["inputs"]) == 1
