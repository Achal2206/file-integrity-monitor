# Ransomware Protector & Simulator - File Integrity Monitor

This project is a powerful File Integrity Monitor (FIM) and Ransomware Protector built using Python and Tkinter. It actively defends your critical files by storing them in a secure vault, monitoring them for malicious modifications, and instantly isolating threats while terminating the offending processes. 

Included is a **Ransomware Simulator** script that safely mimics a ransomware attack so you can observe the active defense mechanisms in action.

## 🚀 Key Features

*   **Active Defense (Real-time Monitoring):** Uses the `watchdog` library to continuously monitor the protected "safe vault" directory. Any unauthorized file modification triggers an immediate security response.
*   **File Integrity Checking:** Computes and verifies SHA-512 hashes. Each protected file's hash is stored in a SQLite database to ensure the file has not been altered or corrupted.
*   **Automated Threat Termination:** Proactively searches for the ransomware process (using `psutil`) and terminates it to stop further damage.
*   **Instant Quarantine:** Compromised files are immediately moved to an isolated quarantine folder, and their permissions are changed to read-only to prevent further execution or encryption.
*   **Security Logging:** Maintains a detailed log of all events, such as file additions, manual integrity checks, and ransomware attacks.
*   **Ransomware Simulator:** A separate script that deliberately modifies a random file in the vault, allowing you to test the FIM's response.

---

## 📂 Directory Structure

*   `ransomware_protector.py`: The main GUI application and FIM engine.
*   `ransomware_simulator.py`: A separate script to simulate ransomware behavior.
*   `safe_vault/`: Directory where your protected files are stored and actively monitored.
*   `quarantine/`: Directory where compromised files are moved upon attack detection.
*   `file_hashes.db`: SQLite database storing the pristine SHA-512 hashes of protected files.
*   `security_events.log`: Log file keeping track of all system operations and security alerts.

---

## 🛠️ Workflows

### 1. Protection Setup Workflow
1. Start `ransomware_protector.py`.
2. Click **Add File to Vault** and select a file to protect.
3. The app copies the file into the `safe_vault/` directory.
4. The app calculates the `SHA-512` hash of the file and stores it securely in `file_hashes.db`.
5. The `watchdog` observer actively listens for changes in `safe_vault/`.

### 2. Simulated Attack Workflow
1. While the protector app is running, run `ransomware_simulator.py`.
2. Confirm the prompt to begin the attack.
3. The simulator picks a random file in `safe_vault/` and appends a fake malicious encrypted payload to it.

### 3. Threat Detection & Mitigation Workflow (Active Defense)
1. The `watchdog` observer detects a file modification in `safe_vault/`.
2. The protector waits `0.5` seconds to ensure the file is released, then computes its new `SHA-512` hash.
3. The new hash is compared against the clean hash in `file_hashes.db`.
4. A **Mismatch** is detected. The active defense triggers:
   *   **Process Kill:** The system searches for the ransomware process and instantly terminates (`kill()`) it.
   *   **Quarantine:** The mutilated file is moved from `safe_vault/` to `quarantine/`.
   *   **Lockdown:** The file's permissions are changed to read-only.
   *   **Cleanup:** The file is removed from the active database tracking.
   *   **Alert:** A large visual alarm and dialog box notify the user, and the action is recorded in `security_events.log`.

---

## ⚙️ Function & Method Glossary

### `ransomware_protector.py`

#### Utility Functions
*   **`init_system()`**: Creates the necessary baseline structure (`safe_vault` folder, `quarantine` folder, sqlite DB for hashes, and the log file).
*   **`get_hash(filepath)`**: Reads a file in chunks (to support large files) and returns its `SHA-512` cryptographic hash.
*   **`log_event(message)`**: Appends a timestamped message to `security_events.log`.

#### `VaultMonitorHandler(FileSystemEventHandler)`
*   **`on_modified(event)`**: Watchdog event listener that triggers when a file in the vault is modified. It delays slightly and calls `check_single_file()`. 

#### `RansomwareProtectorApp` (Main GUI Class)
*   **`__init__(self, root)`**: Initializes the Tkinter user interface, sets up styling, configures layout components, and starts the background Active Defense `Observer` thread.
*   **`on_closing(self)`**: Safely shuts down the `watchdog` observer thread before closing the GUI.
*   **`check_single_file(self, file_path)`**: Fetches the stored hash for a specific file, computes the current hash, and compares them. If they do not match, it triggers `isolate_and_kill()`.
*   **`isolate_and_kill(self, filename, file_path, cursor, conn)`**: The core Active Defense response. It loops through active processes, terminates the attacker script, moves the compromised file to quarantine, revokes write permissions, deletes the DB entry, logs the event, and issues a GUI alert.
*   **`alert_user(self, filename, killed_info)`**: Pops up a warning dialog explaining that an attack was stopped.
*   **`update_listbox(self)`**: Refreshes the GUI listbox containing all actively protected files in the vault.
*   **`add_file(self)`**: GUI helper. Presents a file dialog, copies the selected file to the `safe_vault`, computes the hash, and inserts the record into the database.
*   **`run_check(self)`**: A manual trigger that loops through every file in the database to verify integrity. It handles missing files and manually triggers quarantines for any compromised file it discovers.
*   **`view_logs(self)`**: Opens a new GUI window displaying the contents of `security_events.log`.
*   **`open_quarantine(self)`**: Opens the OS-level file explorer directed at the `quarantine` system directory.

---

### `ransomware_simulator.py`

*   **`simulate_attack()`**: Verifies that you have files protected. Randomly selects a file inside the `safe_vault/` directory and mimics a ransomware encryption by appending binary data to it.

---

## 🖥️ How to Use

1. Ensure required packages are installed (`tkinter`, `sqlite3`, `watchdog`, `psutil`). 
   * *Note: Many are built into Python's standard library, but others like `watchdog` and `psutil` may require `pip install watchdog psutil`*.
2. Run `python ransomware_protector.py`.
3. Add files to the vault using the UI.
4. Run `python ransomware_simulator.py` in a separate terminal.
5. Watch the active defense automatically destroy the attack process and secure your compromised file!
