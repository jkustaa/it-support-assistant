"""Optional envelope protection for an existing SQLCipher key."""

import os
from pathlib import Path
from functools import lru_cache

CONTEXT = {"application": "it-support-assistant", "purpose": "sqlcipher-v1"}


def client(arn):
    import boto3
    from botocore.config import Config

    parts = arn.split(":")
    if (
        len(parts) != 6
        or parts[:3] != ["arn", "aws", "kms"]
        or not parts[3]
        or not parts[5].startswith("key/")
    ):
        raise ValueError("Expected a KMS key ARN")
    return boto3.client(
        "kms",
        region_name=parts[3],
        config=Config(
            ignore_configured_endpoint_urls=True,
            connect_timeout=5,
            read_timeout=10,
            retries={"total_max_attempts": 2},
        ),
    )


def wrap(key, arn, destination):
    if destination.exists() or len(key) != 32:
        raise ValueError("Select a new destination and a 32-byte key")
    service = client(arn)
    blob = service.encrypt(KeyId=arn, Plaintext=key, EncryptionContext=CONTEXT)[
        "CiphertextBlob"
    ]
    if (
        service.decrypt(KeyId=arn, CiphertextBlob=blob, EncryptionContext=CONTEXT)[
            "Plaintext"
        ]
        != key
    ):
        raise ValueError("Verification failed")
    with destination.open("xb") as file:
        os.fchmod(file.fileno(), 0o600)
        file.write(blob)


@lru_cache(maxsize=1)
def unwrap(arn, path):
    source = Path(path)
    if source.is_symlink() or source.stat().st_mode & 0o077:
        raise PermissionError("Use a private KMS blob")
    return client(arn).decrypt(
        KeyId=arn, CiphertextBlob=source.read_bytes(), EncryptionContext=CONTEXT
    )["Plaintext"]
