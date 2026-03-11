import os

from cryptography.fernet import Fernet

from key_security import _to_fernet_key


def main():
    api_key = os.getenv("OPENAI_API_KEY")
    master_key = os.getenv("APP_MASTER_KEY")

    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY first (plain key to encrypt).")
    if not master_key:
        raise RuntimeError("Set APP_MASTER_KEY first (decryption secret).")

    token = Fernet(_to_fernet_key(master_key)).encrypt(api_key.encode("utf-8")).decode("utf-8")
    print("OPENAI_API_KEY_ENC=" + token)


if __name__ == "__main__":
    main()

