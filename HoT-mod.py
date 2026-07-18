import os
import shutil
import sys


EDITABLE_ITEMS = {
    "1": {"name": "Gold Stash", "search_word": b"Gold"}, 
    "2": {"name": "Torment Shards", "search_word": b"NumShards"},
}

def get_target_files():
    default_input = "HoT_profile.dat"
    default_output = "HoT_profile_modded.dat"
    
    # Explicitly pull index 1 out of the system argument array to guarantee a clean string
    if len(sys.argv) > 1:
        input_name = str(sys.argv[1])
        base, ext = os.path.splitext(input_name)
        output_name = f"{base}_modded{ext}"
    else:
        input_name = default_input
        output_name = default_output
        
    return input_name, output_name

def load_and_decrypt_file(filepath, key=4):
    if not os.path.exists(filepath):
        print(f"\n[-] Error: Target file '{filepath}' not found.")
        print("[!] Drop your encrypted game save file in this folder and try again.")
        return None
        
    shutil.copyfile(filepath, filepath + ".bak")
    print(f"[+] Safety backup created at: {filepath}.bak")
    
    with open(filepath, 'rb') as file:
        encrypted_bytes = file.read()
        
    print(f"[*] Automatically performing XOR {key} decryption in memory...")
    decrypted_data = bytearray(b ^ key for b in encrypted_bytes)
    return decrypted_data

def save_and_encrypt(data, filepath, key=4):
    if not data:
        print("[-] Critical Error: Memory buffer is empty. Aborting disk write.")
        return

    print(f"[*] Applying XOR {key} encryption matrix for game compatibility...")
    encrypted_bytes = bytearray(b ^ key for b in data)
    
    with open(filepath, 'wb') as file:
        file.write(encrypted_bytes)
    print(f"\n[+] Success! Game-ready encrypted file written to: {filepath}")

def locate_gold_by_exact_value(data, target_gold):
    """Finds the 'Gold' key instance matching the player's exact wallet size."""
    gold_bytes = target_gold.to_bytes(4, byteorder='little')
    start_pos = 0
    
    while True:
        val_idx = data.find(gold_bytes, start_pos)
        if val_idx == -1:
            break
            
        # Verify it sits inside a Godot variant structure layout
        if val_idx >= 4 and data[val_idx - 4] == 2:
            # Look backwards slightly to confirm the key is 'Gold'
            prefix_chunk = data[max(0, val_idx - 16) : val_idx - 4]
            if b"Gold" in prefix_chunk:
                return val_idx
                
        start_pos = val_idx + 1
    return -1

def locate_shard_index(data, word):
    """Finds the unique shards block automatically."""
    word_index = data.find(word)
    if word_index == -1:
        return -1
        
    for offset in range(len(word), len(word) + 16):
        check_pos = word_index + offset
        if check_pos >= len(data):
            break
        if data[check_pos] == 2:
            return check_pos + 4
    return -1

def modify_dynamic_value(data, item_config):
    name = item_config["name"]
    word = item_config["search_word"]
    
    value_index = -1
    
    # Dynamic workflow routing based on user preference
    if name == "Gold Stash":
        print(f"\n--- {name} Wallet Verification ---")
        while True:
            try:
                gold_input = input("Enter your EXACT current in-game gold stash amount: ").strip()
                target_gold = int(gold_input)
                break
            except ValueError:
                print("[-] Please enter a valid whole number value.")
                
            value_index = locate_gold_by_exact_value(data, target_gold)
        value_index = locate_gold_by_exact_value(data, target_gold)
        if value_index == -1:
            print(f"[-] Error: Could not locate the dynamic 'Gold' key matching balance: {target_gold}")
            return
        current_val = target_gold
    else:
        # Shards bypass verification screens and move straight to editing
        value_index = locate_shard_index(data, word)
        if value_index == -1:
            print(f"[-] Error: Could not locate the tracking block for '{name}'.")
            return
        current_bytes = data[value_index : value_index + 4]
        current_val = int.from_bytes(current_bytes, byteorder='little')

    print(f"\nEditing Option: {name}")
    print(f"-> Current value identified in file: {current_val}")
    
    while True:
        try:
            new_input = input(f"Enter new value for {name}: ").strip()
            new_val = int(new_input)
            if 0 <= new_val <= 9999999: 
                break
            print("[-] Error: Keep your values between 0 and 9,999,999 to prevent game glitches.")
        except ValueError:
            print("[-] Invalid input structure. Please enter a whole integer value.")
            
    new_bytes = new_val.to_bytes(4, byteorder='little')
    for i in range(4):
        data[value_index + i] = new_bytes[i]
        
    print(f"[+] Memory updated: {name} is temporarily set to {new_val}")

def main():
    print("==================================================")
    print(" This is a Halls of Torment modder,")
    print(" made with <3 by 0xha910")
    print("==================================================")
    
    input_file, output_file = get_target_files()
    print(f"[*] Target Encrypted Input:  {input_file}")
    print(f"[*] Target Encrypted Output: {output_file}")
    
    file_data = load_and_decrypt_file(input_file)
    if file_data is None: 
        input("Press Enter to close safely...")
        return 

    while True:
        print("\nAvailable Options:")
        for key, item in EDITABLE_ITEMS.items():
            print(f"  [{key}] Edit {item['name']}")
        print("  [Q] Save and Exit")
        
        choice = input("\nSelect an option: ").strip().upper()
        
        if choice == 'Q':
            save_and_encrypt(file_data, output_file)
            break
        elif choice in EDITABLE_ITEMS:
            modify_dynamic_value(file_data, EDITABLE_ITEMS[choice])
        else:
            print("[-] Invalid selection. Choose a menu index or Q.")
            continue
            
        while True:
            cont = input("\nDo you want to continue editing? (yes/no): ").strip().lower()
            if cont in ['yes', 'y']:
                break 
            elif cont in ['no', 'n']:
                save_and_encrypt(file_data, output_file)
                return
            else:
                print("[-] Please type 'yes' or 'no'.")

if __name__ == "__main__":
    main()
