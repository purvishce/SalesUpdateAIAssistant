import base64
import hashlib
import os

from cryptography.fernet import Fernet
from dotenv import load_dotenv


load_dotenv()


def _to_fernet_key(master_key: str) -> bytes:
    # Accept either a Fernet key or a passphrase.
    if len(master_key) == 44 and master_key.endswith("="):
        return master_key.encode("utf-8")
    digest = hashlib.sha256(master_key.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


def decrypt_secret(encrypted_value: str, master_key: str) -> str:
    fernet_key = _to_fernet_key(master_key)
    return Fernet(fernet_key).decrypt(encrypted_value.encode("utf-8")).decode("utf-8")


def get_openai_api_key() -> str:
    # Recommended for production/Hugging Face: encrypted key + separate master key.
    encrypted_key = os.getenv("OPENAI_API_KEY_ENC")
    master_key = os.getenv("APP_MASTER_KEY")
    if encrypted_key:
        if not master_key:
            raise RuntimeError("APP_MASTER_KEY is required when OPENAI_API_KEY_ENC is set.")
        return decrypt_secret(encrypted_key, master_key)

    # Local development fallback.
    plain_key = os.getenv("OPENAI_API_KEY")
    if plain_key:
        return plain_key

    raise RuntimeError(
        "Missing API key. Set OPENAI_API_KEY or OPENAI_API_KEY_ENC + APP_MASTER_KEY."
    )
