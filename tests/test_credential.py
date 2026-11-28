from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from exporide.credential import (
    CredentialError,
    CredentialIssuer,
    CredentialVerifier,
    NonTransferableError,
)


def make_credential():
    issuer = CredentialIssuer()
    issued_at = datetime(2026, 1, 5, 22, tzinfo=UTC)
    credential = issuer.issue("rider_001", 1, issued_at=issued_at, ttl_days=7)
    return issuer, credential, issued_at


def test_signed_credential_roundtrip_and_verification() -> None:
    issuer, credential, issued_at = make_credential()
    verifier = CredentialVerifier(issuer.public_key)
    assert verifier.verify(credential, holder_ref="rider_001", now=issued_at + timedelta(hours=1))
    restored = type(credential).from_json(credential.to_json())
    assert restored == credential


def test_serialized_credential_does_not_disclose_rider_identifier() -> None:
    _, credential, _ = make_credential()
    assert "rider_001" not in credential.to_json()


def test_demo_issuer_is_deterministic() -> None:
    first = CredentialIssuer.from_seed(20261128)
    second = CredentialIssuer.from_seed(20261128)
    assert first.public_key_pem == second.public_key_pem


def test_soulbound_transfer_is_rejected() -> None:
    _, credential, _ = make_credential()
    with pytest.raises(NonTransferableError):
        credential.transfer("rider_002")


def test_holder_mismatch_is_rejected() -> None:
    issuer, credential, issued_at = make_credential()
    with pytest.raises(CredentialError, match="Holder"):
        CredentialVerifier(issuer.public_key).verify(
            credential, holder_ref="rider_002", now=issued_at + timedelta(hours=1)
        )


def test_tampering_is_rejected() -> None:
    issuer, credential, issued_at = make_credential()
    tampered = replace(credential, units=credential.units + 1)
    with pytest.raises(CredentialError, match="signature"):
        CredentialVerifier(issuer.public_key).verify(
            tampered,
            holder_ref="rider_001",
            now=issued_at + timedelta(hours=1),
            prevent_replay=False,
        )


def test_replay_is_rejected() -> None:
    issuer, credential, issued_at = make_credential()
    verifier = CredentialVerifier(issuer.public_key)
    now = issued_at + timedelta(hours=1)
    verifier.verify(credential, holder_ref="rider_001", now=now)
    with pytest.raises(CredentialError, match="replay"):
        verifier.verify(credential, holder_ref="rider_001", now=now)


def test_expired_credential_is_rejected() -> None:
    issuer, credential, issued_at = make_credential()
    with pytest.raises(CredentialError, match="valid"):
        CredentialVerifier(issuer.public_key).verify(
            credential, holder_ref="rider_001", now=issued_at + timedelta(days=8)
        )
