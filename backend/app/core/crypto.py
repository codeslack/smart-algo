from cryptography.fernet import Fernet, MultiFernet
from app.core.config import settings

class Cipher:
    def __init__(self):
        # Convert your list of strings into Fernet instances
        fernet_instances = [Fernet(k) for k in settings.fernet_key_list]
        # MultiFernet uses the first instance for all encryptions
        self.multi_fernet = MultiFernet(fernet_instances)

    def encrypt(self, data: str) -> str:
        """Encrypts data using the primary (first) key."""
        return self.multi_fernet.encrypt(data.encode("utf-8")).decode("utf-8")

    def decrypt(self, token: str) -> str:
        """Decrypts data using any valid key in the list."""
        return self.multi_fernet.decrypt(token.encode("utf-8")).decode("utf-8")

    def rotate_token(self, token: str) -> str:
        """
        Re-encrypts an old token with the new primary key 
        without changing the original timestamp.
        """
        return self.multi_fernet.rotate(token.encode("utf-8")).decode("utf-8")

cipher = Cipher()

# How to use this class
# Example logic for a background task or script
# def migrate_database_records(db_session):
#     records = db_session.query(MyModel).all()
#     for record in records:
#         # rotate() decrypts with old key and re-encrypts with the new primary
#         record.encrypted_field = cipher.rotate_token(record.encrypted_field)
#     db_session.commit()

