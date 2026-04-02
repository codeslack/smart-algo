import os
from cryptography.fernet import Fernet

def update_env_fernet_keys(env_path=".env", num_keys=3):
    # Generate new base64 keys
    new_keys = [Fernet.generate_key().decode() for _ in range(num_keys)]
    
    # Read existing .env content
    lines = []
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            lines = f.readlines()

    # Find and update FERNET_KEYS line or add a new one
    key_found = False
    new_line = f'FERNET_KEYS="{",".join(new_keys)}"\n'
    
    with open(env_path, "w") as f:
        for line in lines:
            if line.startswith("FERNET_KEYS="):
                # If rotating, you might want to keep the old key:
                # old_keys = line.split('=')[1].strip().replace('"', '')
                # f.write(f'FERNET_KEYS="{new_keys[0]},{old_keys}"\n')
                f.write(new_line)
                key_found = True
            else:
                f.write(line)
        
        if not key_found:
            f.write(new_line)
    
    print(f"Successfully updated {env_path} with {len(new_keys)} new key(s).")

if __name__ == "__main__":
    update_env_fernet_keys()
