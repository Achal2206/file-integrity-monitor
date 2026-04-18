import os
import random
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VAULT_DIR = os.path.join(BASE_DIR, "safe_vault")

def simulate_attack():
    print(f"[*] Connecting to vault directory: {VAULT_DIR}")
    if not os.path.exists(VAULT_DIR):
        print("[!] Vault directory does not exist. Please use the application to secure a file first.")
        return
        
    files = os.listdir(VAULT_DIR)
    if not files:
        print("[!] No files in the vault to attack. Please add files via the application.")
        return
        
    target_file = random.choice(files)
    target_path = os.path.join(VAULT_DIR, target_file)
    
    print(f"[*] Targeting file: {target_file}")
    print("[*] Simulating malicious encryption payload...")
    time.sleep(1)
    
    # Simulate encryption by appending random data
    try:
        with open(target_path, 'ab') as f:
            f.write(b"---ENCRYPTED_BY_RANSOMWARE_SIMULATOR---")
        print(f"[+] SUCCESS! Mutilated and modified {target_file}")
        print("[*] Ransomware complete. Now run 'Integrity Check' in the application to observe file isolation.")
    except PermissionError:
        print("[!] Access denied! The file might already be in quarantine.")
    except Exception as e:
        print(f"[!] Failed to modify file: {e}")

if __name__ == "__main__":
    print("=====================================================")
    print("        RANSOMWARE SIMULATOR SCRIPT (VM1)           ")
    print("=====================================================")
    print("WARNING: This will deliberately corrupt a random file")
    print("         in the 'safe_vault' directory.")
    print("=====================================================")
    choice = input("Proceed with simulated attack? (y/n): ")
    if choice.lower() == 'y':
        simulate_attack()
    else:
        print("Aborted.")
