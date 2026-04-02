from app.core.crypto import cipher
from app.core.config import settings

def verify_rotation_logic():
    print(f"Total keys loaded: {len(settings.fernet_key_list)}")
    
    test_data = "Pandemic-Era-Secret-123"
    
    # 1. Test Encryption (Uses first key)
    encrypted = cipher.encrypt(test_data)
    print("✓ Encryption successful.")

    # 2. Test Decryption (Can use any key in list)
    decrypted = cipher.decrypt(encrypted)
    assert decrypted == test_data
    print("✓ Decryption successful.")

    # 3. Test Rotation
    # This verifies that old tokens can be 'upgraded' to the new primary key
    rotated = cipher.rotate_token(encrypted)
    assert cipher.decrypt(rotated) == test_data
    print("✓ Token rotation successful.")

if __name__ == "__main__":
    verify_rotation_logic()
