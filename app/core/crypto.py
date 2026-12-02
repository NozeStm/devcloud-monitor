"""Chiffrement symétrique AES-256-GCM des secrets stockés en base.

Format stocké : base64( nonce (12 octets) + texte chiffré + tag d'authenticité )
GCM garantit à la fois la confidentialité et l'intégrité : un texte chiffré
modifié en base sera détecté au déchiffrement.
"""
import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings

NONCE_SIZE = 12


def _load_key() -> bytes:
    key = base64.urlsafe_b64decode(settings.aes_key)
    if len(key) != 32:
        raise ValueError("AES_KEY doit faire 32 octets (AES-256)")
    return key


_aesgcm = AESGCM(_load_key())


def encrypt(plaintext: str) -> str:
    """Chiffre une chaîne et renvoie le résultat encodé en base64."""
    nonce = os.urandom(NONCE_SIZE)  # nouveau nonce aléatoire à chaque chiffrement
    ciphertext = _aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii")


def decrypt(token: str) -> str:
    """Déchiffre une chaîne produite par encrypt()."""
    data = base64.urlsafe_b64decode(token)
    nonce, ciphertext = data[:NONCE_SIZE], data[NONCE_SIZE:]
    return _aesgcm.decrypt(nonce, ciphertext, None).decode("utf-8")
