from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from basic_rest_api.customer.models import Customer
from basic_rest_api.customer.schemas import CustomerCreate, CustomerPatch, CustomerRead

VALID = {
    "given_name": "Ada",
    "family_name": "Lovelace",
    "email_address": "ada@example.com",
}


def test_create_accepts_valid_data_without_phone() -> None:
    customer = CustomerCreate(**VALID)

    assert customer.phone_number is None


def test_create_strips_whitespace() -> None:
    customer = CustomerCreate(**VALID | {"given_name": "  Ada  ", "family_name": "\tLovelace\n"})

    assert customer.given_name == "Ada"
    assert customer.family_name == "Lovelace"


def test_create_normalises_phone_number() -> None:
    customer = CustomerCreate(**VALID | {"phone_number": "+1 650 253 0000"})

    assert customer.phone_number == "tel:+1-650-253-0000"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("given_name", ""),
        ("given_name", "   "),
        ("family_name", "x" * 51),
        ("email_address", "not-an-email"),
        ("email_address", "a" * 39 + "@example.com"),
        ("phone_number", "12345"),
    ],
)
def test_create_rejects_invalid_field(field: str, value: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        CustomerCreate(**VALID | {field: value})

    assert exc_info.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize("field", ["given_name", "family_name", "email_address"])
def test_create_requires_field(field: str) -> None:
    data = dict(VALID)
    del data[field]

    with pytest.raises(ValidationError):
        CustomerCreate(**data)


def test_create_accepts_name_at_max_length() -> None:
    assert CustomerCreate(**VALID | {"family_name": "x" * 50}).family_name == "x" * 50


def test_patch_only_includes_fields_that_were_sent() -> None:
    patch = CustomerPatch(given_name="Augusta")

    assert patch.model_dump(exclude_unset=True) == {"given_name": "Augusta"}


@pytest.mark.parametrize("field", ["given_name", "family_name", "email_address"])
def test_patch_rejects_null_for_required_column(field: str) -> None:
    with pytest.raises(ValidationError, match="may be omitted but not null"):
        CustomerPatch(**{field: None})


def test_patch_allows_null_phone_number() -> None:
    patch = CustomerPatch(phone_number=None)

    assert patch.model_dump(exclude_unset=True) == {"phone_number": None}


def test_patch_validates_values() -> None:
    with pytest.raises(ValidationError):
        CustomerPatch(email_address="not-an-email")


def test_read_builds_from_model_instance() -> None:
    now = datetime(2026, 12, 15, tzinfo=UTC)
    model = Customer(id=7, created_time=now, last_modified_time=now, **VALID)

    read = CustomerRead.model_validate(model)

    assert read.id == 7
    assert read.email_address == "ada@example.com"
    assert read.created_time == now
