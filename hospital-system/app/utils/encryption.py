import base64
import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding
from flask import current_app

def _get_key():
    key = current_app.config['ENCRYPTION_KEY'].encode('utf-8')
    return key[:32].ljust(32, b'0')

def encrypt(plaintext: str) -> str:
    if not plaintext:
        return ''
    key = _get_key()
    iv = os.urandom(16)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plaintext.encode('utf-8')) + padder.finalize()
    ct = encryptor.update(padded) + encryptor.finalize()
    return base64.b64encode(iv + ct).decode('utf-8')

def decrypt(ciphertext: str) -> str:
    if not ciphertext:
        return ''
    try:
        key = _get_key()
        raw = base64.b64decode(ciphertext.encode('utf-8'))
        iv, ct = raw[:16], raw[16:]
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded = decryptor.update(ct) + decryptor.finalize()
        unpadder = padding.PKCS7(128).unpadder()
        return (unpadder.update(padded) + unpadder.finalize()).decode('utf-8')
    except Exception:
        return '[Decryption Error]'
