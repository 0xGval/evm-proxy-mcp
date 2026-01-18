"""Tests for proxy detector module."""

import pytest

from src.proxy_detector import ProxyDetector, ProxyResult, PROXY_TYPES, ZERO_ADDRESS
from src.config import SUPPORTED_CHAINS


class TestProxyDetectorInit:
    """Tests for ProxyDetector initialization."""

    def test_init_with_valid_chain(self):
        """Should initialize with valid chain."""
        detector = ProxyDetector(chain="ethereum")
        assert detector.web3 is not None

    def test_init_with_custom_rpc(self):
        """Should initialize with custom RPC URL."""
        detector = ProxyDetector(rpc_url="https://ethereum.publicnode.com")
        assert detector.web3 is not None

    def test_init_with_invalid_chain_no_rpc(self):
        """Should raise error for invalid chain without RPC."""
        with pytest.raises(ValueError) as exc_info:
            ProxyDetector(chain="invalid_chain")
        assert "Unsupported chain" in str(exc_info.value)

    def test_init_with_invalid_chain_with_rpc(self):
        """Should work with invalid chain if RPC is provided."""
        detector = ProxyDetector(
            rpc_url="https://ethereum.publicnode.com",
            chain="invalid_chain"
        )
        assert detector.web3 is not None


class TestProxyTypes:
    """Tests for proxy type constants."""

    def test_all_proxy_types_defined(self):
        """All expected proxy types should be defined."""
        expected_types = [
            "EIP1967_TRANSPARENT",
            "EIP1967_BEACON",
            "EIP1822_UUPS",
            "ZEPPELIN_LEGACY",
            "EIP1167_MINIMAL",
            "GNOSIS_SAFE",
            "DIAMOND_EIP2535",
            "EIP897_DELEGATE",
            "CUSTOM",
        ]
        for ptype in expected_types:
            assert ptype in PROXY_TYPES, f"Missing proxy type: {ptype}"

    def test_proxy_type_values_are_readable(self):
        """Proxy type values should be human-readable strings."""
        for key, value in PROXY_TYPES.items():
            assert isinstance(value, str)
            assert len(value) > 5  # Should be a descriptive name


class TestProxyResult:
    """Tests for ProxyResult dataclass."""

    def test_proxy_result_defaults(self):
        """ProxyResult should have correct defaults."""
        result = ProxyResult(
            address="0x1234567890123456789012345678901234567890",
            is_proxy=False,
            proxy_type=None,
            implementation=None,
            admin=None,
            beacon=None,
        )
        assert result.facets == []
        assert result.details == {}

    def test_proxy_result_with_implementation(self):
        """ProxyResult should store implementation correctly."""
        result = ProxyResult(
            address="0x1234567890123456789012345678901234567890",
            is_proxy=True,
            proxy_type=PROXY_TYPES["EIP1967_TRANSPARENT"],
            implementation="0x0987654321098765432109876543210987654321",
            admin="0xabcdefabcdefabcdefabcdefabcdefabcdefabcd",
            beacon=None,
        )
        assert result.is_proxy is True
        assert result.implementation is not None
        assert result.admin is not None


class TestSlotToAddress:
    """Tests for _slot_to_address helper."""

    @pytest.fixture
    def detector(self):
        """Create a detector for testing."""
        return ProxyDetector(chain="ethereum")

    def test_zero_value_returns_none(self, detector):
        """Zero value should return None."""
        assert detector._slot_to_address("0x0") is None
        assert detector._slot_to_address("0x" + "0" * 64) is None

    def test_empty_value_returns_none(self, detector):
        """Empty value should return None."""
        assert detector._slot_to_address("") is None
        assert detector._slot_to_address("0x") is None

    def test_valid_address_extraction(self, detector):
        """Valid address should be extracted from slot value."""
        # Address padded to 32 bytes
        slot_value = "0x000000000000000000000000c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
        result = detector._slot_to_address(slot_value)
        assert result is not None
        assert result.lower() == "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"

    def test_checksum_address_returned(self, detector):
        """Returned address should be checksummed."""
        slot_value = "0x000000000000000000000000c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
        result = detector._slot_to_address(slot_value)
        # Checksum addresses have mixed case
        assert result == "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"


class TestZeroAddress:
    """Tests for ZERO_ADDRESS constant."""

    def test_zero_address_format(self):
        """Zero address should be correctly formatted."""
        assert ZERO_ADDRESS == "0x" + "0" * 40
        assert len(ZERO_ADDRESS) == 42
