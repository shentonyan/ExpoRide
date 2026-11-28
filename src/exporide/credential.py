from __future__ import annotations

import base64
import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


class CredentialError(ValueError):
    pass


class NonTransferableError(CredentialError):
    pass


@dataclass(frozen=True)
class SoulboundCredential:
    credential_id: str
    holder_commitment: str
    units: int
    issued_at: datetime
    expires_at: datetime
    scope: str
    signature: bytes

    def transfer(self, new_holder: str) -> None:
        raise NonTransferableError("Soulbound credentials cannot be transferred.")

    def public_claims(self) -> dict[str, object]:
        return {
            "credential_id": self.credential_id,
            "units": self.units,
            "issued_at": self.issued_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "scope": self.scope,
        }

    def _payload(self) -> bytes:
        return json.dumps(
            {
                "credential_id": self.credential_id,
                "holder_commitment": self.holder_commitment,
                "units": self.units,
                "issued_at": self.issued_at.isoformat(),
                "expires_at": self.expires_at.isoformat(),
                "scope": self.scope,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

    def to_json(self) -> str:
        return json.dumps(
            {
                "payload": json.loads(self._payload()),
                "signature": base64.b64encode(self.signature).decode("ascii"),
                "signature_algorithm": "Ed25519",
            },
            sort_keys=True,
        )

    @classmethod
    def from_json(cls, document: str) -> SoulboundCredential:
        parsed = json.loads(document)
        if parsed.get("signature_algorithm") != "Ed25519":
            raise CredentialError("Unsupported signature algorithm.")
        payload = parsed["payload"]
        return cls(
            credential_id=payload["credential_id"],
            holder_commitment=payload["holder_commitment"],
            units=int(payload["units"]),
            issued_at=datetime.fromisoformat(payload["issued_at"]),
            expires_at=datetime.fromisoformat(payload["expires_at"]),
            scope=payload["scope"],
            signature=base64.b64decode(parsed["signature"], validate=True),
        )


class CredentialIssuer:
    def __init__(self, private_key: Ed25519PrivateKey | None = None) -> None:
        self._private_key = private_key or Ed25519PrivateKey.generate()

    @classmethod
    def from_seed(cls, seed: int) -> CredentialIssuer:
        material = hashlib.sha256(f"exporide-demo-key:{seed}".encode()).digest()
        return cls(Ed25519PrivateKey.from_private_bytes(material))

    @property
    def public_key(self) -> Ed25519PublicKey:
        return self._private_key.public_key()

    @property
    def public_key_pem(self) -> str:
        return self.public_key.public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("ascii")

    @property
    def public_key_fingerprint(self) -> str:
        raw = self.public_key.public_bytes(
            serialization.Encoding.Raw,
            serialization.PublicFormat.Raw,
        )
        return hashlib.sha256(raw).hexdigest()

    def issue(
        self,
        rider_ref: str,
        units: int,
        *,
        issued_at: datetime,
        ttl_days: int,
        scope: str = "low_exposure_shift",
    ) -> SoulboundCredential:
        if units <= 0 or ttl_days <= 0:
            raise CredentialError("Credential units and TTL must be positive.")
        credential_id = str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"exporide:{rider_ref}:{issued_at.isoformat()}:{units}:{scope}",
            )
        )
        holder_commitment = hashlib.sha256(rider_ref.encode("utf-8")).hexdigest()
        unsigned = SoulboundCredential(
            credential_id=credential_id,
            holder_commitment=holder_commitment,
            units=units,
            issued_at=issued_at,
            expires_at=issued_at + timedelta(days=ttl_days),
            scope=scope,
            signature=b"",
        )
        return SoulboundCredential(
            credential_id=unsigned.credential_id,
            holder_commitment=unsigned.holder_commitment,
            units=unsigned.units,
            issued_at=unsigned.issued_at,
            expires_at=unsigned.expires_at,
            scope=unsigned.scope,
            signature=self._private_key.sign(unsigned._payload()),
        )


class CredentialVerifier:
    def __init__(self, public_key: Ed25519PublicKey) -> None:
        self._public_key = public_key
        self._seen: set[str] = set()

    def verify(
        self,
        credential: SoulboundCredential,
        *,
        holder_ref: str,
        now: datetime | None = None,
        prevent_replay: bool = True,
    ) -> bool:
        current = now or datetime.now(UTC)
        if not credential.issued_at <= current <= credential.expires_at:
            raise CredentialError("Credential is not currently valid.")
        expected_commitment = hashlib.sha256(holder_ref.encode("utf-8")).hexdigest()
        if credential.holder_commitment != expected_commitment:
            raise CredentialError("Holder binding does not match the presenting rider.")
        try:
            self._public_key.verify(credential.signature, credential._payload())
        except InvalidSignature as exc:
            raise CredentialError("Credential signature is invalid.") from exc
        if prevent_replay:
            if credential.credential_id in self._seen:
                raise CredentialError("Credential replay detected.")
            self._seen.add(credential.credential_id)
        return True
