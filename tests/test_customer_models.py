from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from basic_rest_api.customer.models import Customer


def make_customer(**overrides: object) -> Customer:
    fields = {
        "given_name": "Ada",
        "family_name": "Lovelace",
        "email_address": "ada@example.com",
    } | overrides
    return Customer(**fields)


def test_insert_assigns_id_and_utc_timestamps(session: Session) -> None:
    customer = make_customer()
    session.add(customer)
    session.commit()

    assert customer.id == 1
    assert customer.phone_number is None
    assert customer.created_time.tzinfo == UTC
    assert customer.last_modified_time.tzinfo == UTC


def test_timestamps_are_utc_after_reload(session: Session) -> None:
    session.add(make_customer())
    session.commit()
    session.expire_all()

    customer = session.get(Customer, 1)

    # SQLite stores naive datetimes; UTCDateTime must reattach UTC on load.
    assert customer is not None
    assert customer.created_time.tzinfo == UTC


def test_update_bumps_last_modified_time_only(session: Session) -> None:
    customer = make_customer()
    session.add(customer)
    session.commit()
    created, modified = customer.created_time, customer.last_modified_time

    customer.given_name = "Augusta"
    session.commit()

    assert customer.created_time == created
    assert customer.last_modified_time > modified


def test_non_utc_datetime_is_stored_as_utc(session: Session) -> None:
    eastern = timezone(timedelta(hours=-5))
    customer = make_customer(created_time=datetime(2026, 1, 1, 7, 0, tzinfo=eastern))
    session.add(customer)
    session.commit()
    session.expire_all()

    reloaded = session.get(Customer, customer.id)

    assert reloaded is not None
    assert reloaded.created_time == datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def test_email_address_is_unique_ignoring_case(session: Session) -> None:
    session.add(make_customer(email_address="ada@example.com"))
    session.commit()

    session.add(make_customer(email_address="ADA@Example.com"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_email_address_keeps_original_case(session: Session) -> None:
    customer = make_customer(email_address="Ada@Example.com")
    session.add(customer)
    session.commit()
    session.expire_all()

    assert session.get(Customer, customer.id).email_address == "Ada@Example.com"
