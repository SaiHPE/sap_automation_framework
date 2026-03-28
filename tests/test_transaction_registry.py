import pytest

from src.domain.transactions import (
    SUPPORTED_TRANSACTION_CODES,
    SUPPORTED_TRANSACTIONS,
    get_transaction_definition,
)


def test_supported_transactions_include_db02() -> None:
    assert SUPPORTED_TRANSACTION_CODES == ("SM50", "SM51", "ST06", "DB02")
    assert [item.code for item in SUPPORTED_TRANSACTIONS] == list(SUPPORTED_TRANSACTION_CODES)


def test_get_transaction_definition_normalizes_code() -> None:
    definition = get_transaction_definition(" db02 ")

    assert definition.code == "DB02"
    assert definition.label == "DBA Cockpit Databases"


def test_get_transaction_definition_rejects_unknown_code() -> None:
    with pytest.raises(ValueError, match="Unsupported transaction"):
        get_transaction_definition("SM37")
