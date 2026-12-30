"""
Run this ONCE to generate all cryptographic keys for PROVENANCE.
Paste the output into your .env file.

Usage:
    python scripts/generate_keys.py
"""
import base64
import os
import secrets


def main():
    print("\n" + "=" * 60)
    print("  PROVENANCE — Cryptographic Key Generator")
    print("=" * 60)
    print("\nCopy the values below into your .env file.\n")
    print("⚠  Keep these secret. Never commit .env to git.\n")

    # JWT secret (64 random bytes → 128 hex chars)
    jwt_secret = secrets.token_hex(64)
    print(f"JWT_SECRET={jwt_secret}\n")

    # HMAC key for audit chain (64 random bytes → 128 hex chars)
    hmac_key = secrets.token_hex(64)
    print(f"AUDIT_HMAC_KEY={hmac_key}\n")

    # Ed25519 key pair
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        private_key = Ed25519PrivateKey.generate()
        public_key  = private_key.public_key()

        # Serialize as raw 32-byte keys (compact, used by our audit service)
        from cryptography.hazmat.primitives.serialization import (
            Encoding, PublicFormat, PrivateFormat, NoEncryption,
        )
        priv_bytes = private_key.private_bytes(
            Encoding.Raw, PrivateFormat.Raw, NoEncryption()
        )
        pub_bytes = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)

        priv_b64 = base64.b64encode(priv_bytes).decode()
        pub_b64  = base64.b64encode(pub_bytes).decode()
        print(f"ED25519_PRIVATE_KEY={priv_b64}")
        print(f"ED25519_PUBLIC_KEY={pub_b64}\n")
    except ImportError:
        print("# cryptography library not installed — skipping Ed25519 keys")
        print("# Install with: pip install cryptography\n")

    # AES-256 key (32 random bytes)
    aes_key = base64.b64encode(os.urandom(32)).decode()
    print(f"AES_ENCRYPTION_KEY={aes_key}\n")

    print("=" * 60)
    print("Done. These keys are shown ONCE — save them now.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
