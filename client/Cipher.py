import random
import base64
import hashlib
import datetime

class Cipher:
    def __init__(self, seed):
        self.seed = seed
        self.update_salt()

    def update_salt(self):
        current_time = datetime.datetime.utcnow()
        self.salt = current_time.strftime("%Y%m%d%H")
        self.update_cipher()

    def update_cipher(self):
        combined_seed = f"{self.seed}{self.salt}"
        random.seed(int(hashlib.sha256(combined_seed.encode()).hexdigest(), 16))

    def encode(self, text):
        self.update_salt()
        encoded = text.encode('utf-8')
        for _ in range(3):
            key = bytes(random.randint(0, 255) for _ in range(len(encoded)))
            encoded = bytes(a ^ b for a, b in zip(encoded, key))
        return base64.b64encode(encoded).decode('ascii')

    def decode(self, text, encode_time):
        try:
            self.salt = encode_time
            self.update_cipher()
            decoded = base64.b64decode(text)
            for _ in range(3):
                key = bytes(random.randint(0, 255) for _ in range(len(decoded)))
                decoded = bytes(a ^ b for a, b in zip(decoded, key))
            return decoded.decode('utf-8')
        except Exception as e:
            return f"Ошибка декодирования: {str(e)}"

    @classmethod
    def from_seed(cls, seed):
        return cls(seed)