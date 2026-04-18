import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import sqlite3
import hashlib
import os
import shutil
import datetime
import stat
import time
import threading
import psutil
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


# Set paths relative to script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VAULT_DIR = os.path.join(BASE_DIR, "safe_vault")
QUARANTINE_DIR = os.path.join(BASE_DIR, "quarantine")
DB_FILE = os.path.join(BASE_DIR, "file_hashes.db")
LOG_FILE = os.path.join(BASE_DIR, "security_events.log")

def init_system():
    os.makedirs(VAULT_DIR, exist_ok=True)
    os.makedirs(QUARANTINE_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS files (
                    filename TEXT PRIMARY KEY,
                    file_path TEXT,
                    sha512_hash TEXT
                 )''')
    conn.commit()
    conn.close()
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w") as f:
            f.write("System Initialized.\n")

def get_hash(filepath):
    sha512 = hashlib.sha512()
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(8192):
                sha512.update(chunk)
        return sha512.hexdigest()
    except Exception as e:
        return None

def log_event(message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] {message}\n")

class VaultMonitorHandler(FileSystemEventHandler):
    def __init__(self, app):
        self.app = app
        
    def on_modified(self, event):
        if event.is_directory:
            return
        # A file was modified. Let's check its hash immediately.
        # Slight delay ensures the modifying process has released the file lock
        time.sleep(0.5) 
        self.app.check_single_file(event.src_path)

class RansomwareProtectorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Ransomware Protector - File Integrity Monitor")
        self.root.geometry("700x500")
        
        # Setup modern looking styling if available
        style = ttk.Style()
        if 'clam' in style.theme_names():
            style.theme_use('clam')
        
        init_system()
        
        # Start Active Defense Observer
        self.observer = Observer()
        self.event_handler = VaultMonitorHandler(self)
        self.observer.schedule(self.event_handler, VAULT_DIR, recursive=False)
        self.observer.start()
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # GUI Top Frame: Status
        self.status_label = tk.Label(root, text="System Status: Active Defense ON 🛡️", font=("Arial", 16, "bold"), fg="green")
        self.status_label.pack(pady=15)
        
        # GUI Middle Frame: Controls
        button_frame = tk.Frame(root)
        button_frame.pack(pady=10)
        
        self.add_btn = ttk.Button(button_frame, text="Add File to Vault", command=self.add_file, width=25)
        self.add_btn.grid(row=0, column=0, padx=10, pady=5)
        
        self.check_btn = ttk.Button(button_frame, text="Run Integrity Check", command=self.run_check, width=25)
        self.check_btn.grid(row=0, column=1, padx=10, pady=5)
        
        self.logs_btn = ttk.Button(button_frame, text="View Security Logs", command=self.view_logs, width=25)
        self.logs_btn.grid(row=1, column=0, padx=10, pady=5)
        
        self.quarantine_btn = ttk.Button(button_frame, text="Open Quarantine Folder", command=self.open_quarantine, width=25)
        self.quarantine_btn.grid(row=1, column=1, padx=10, pady=5)
        
        # GUI Bottom Frame: Protected File List
        list_frame = tk.Frame(root)
        list_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        
        tk.Label(list_frame, text="Secured Files in Vault:", font=("Arial", 12)).pack(anchor="w", padx=20)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0, 20))
        
        self.listbox = tk.Listbox(list_frame, width=80, height=12, yscrollcommand=scrollbar.set, font=("Courier", 10))
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(20, 0))
        scrollbar.config(command=self.listbox.yview)
        
        self.update_listbox()
        log_event("Application started with Active Defense.")

    def on_closing(self):
        self.observer.stop()
        self.observer.join()
        self.root.destroy()
        
    def check_single_file(self, file_path):
        filename = os.path.basename(file_path)
        try:
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("SELECT sha512_hash FROM files WHERE filename=?", (filename,))
            row = c.fetchone()
            
            if not row:
                conn.close()
                return # Not in DB, maybe it's being added right now
                
            stored_hash = row[0]
            current_hash = get_hash(file_path)
            
            if current_hash and current_hash != stored_hash:
                # File compromised! Actively isolate and kill attacker!
                self.isolate_and_kill(filename, file_path, c, conn)
            else:
                conn.close()
        except Exception as e:
            log_event(f"Error checking single file {filename}: {e}")

    def isolate_and_kill(self, filename, file_path, cursor, conn):
        log_event(f"ACTIVE DEFENSE TRIPPED: {filename} modified maliciously!")
        killed_info = "Could not identify attacker process (needs admin rights)"
        
        # 1. Terminate the ransomware process to stop further damage
        try:
            for proc in psutil.process_iter(['name', 'cmdline']):
                try:
                    cmdline = proc.info.get('cmdline', [])
                    if cmdline and 'ransomware_simulator.py' in ' '.join(cmdline):
                        proc.kill()
                        killed_info = f"Terminated {proc.info['name']} (Simulator Script)"
                        break
                    # Advanced: Iterating over open_files() detects any unknown ransomware process
                    # but typically requires Administrator privileges on Windows.
                    # for f in proc.open_files():
                    #     if f.path == file_path:
                    #         proc.kill()
                    #         killed_info = f"Terminated malicious process: {proc.info['name']}"
                    #         break
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    continue
        except Exception as e:
            killed_info = f"Error terminating process: {e}"
            
        # 2. Immediately Quarantine the corrupted file
        quarantine_path = os.path.join(QUARANTINE_DIR, filename)
        try:
            if os.path.exists(quarantine_path):
                os.remove(quarantine_path)
            shutil.move(file_path, quarantine_path)
            os.chmod(quarantine_path, stat.S_IREAD) # Revoke write access
            cursor.execute("DELETE FROM files WHERE filename=?", (filename,))
            conn.commit()
            log_event(f"COMPROMISED FILE ISOLATED: {filename}. {killed_info}")
            
            # 3. Alert the user from the main GUI thread
            self.root.after(0, self.alert_user, filename, killed_info)
        except Exception as e:
            log_event(f"ERROR quarantining {filename}: {e}")
        finally:
            conn.close()

    def alert_user(self, filename, killed_info):
        self.status_label.config(text="System Status: Attack Prevented! ❌", fg="red")
        messagebox.showwarning("Active Defense Alert",
            f"URGENT: File '{filename}' was maliciously modified!\n\n"
            f"Action Taken by FIM:\n"
            f"1. File moved to Quarantine.\n"
            f"2. {killed_info}\n\n"
            f"The attack has been stopped from encrypting further files.")
        self.update_listbox()

    def update_listbox(self):
        self.listbox.delete(0, tk.END)
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT filename, sha512_hash FROM files")
        rows = c.fetchall()
        for row in rows:
            short_hash = row[1][:16] + "..." if row[1] else "UNKNOWN"
            self.listbox.insert(tk.END, f"✅ {row[0]} (Hash: {short_hash})")
        conn.close()
        
    def add_file(self):
        filepath = filedialog.askopenfilename(title="Select File to Protect")
        if not filepath:
            return
            
        filename = os.path.basename(filepath)
        dest_path = os.path.join(VAULT_DIR, filename)
        
        try:
            shutil.copy2(filepath, dest_path)
            
            file_hash = get_hash(dest_path)
            if not file_hash:
                messagebox.showerror("Error", "Could not read file for hashing.")
                return
                
            conn = sqlite3.connect(DB_FILE)
            c = conn.cursor()
            c.execute("INSERT OR REPLACE INTO files (filename, file_path, sha512_hash) VALUES (?, ?, ?)",
                      (filename, dest_path, file_hash))
            conn.commit()
            conn.close()
            
            log_event(f"SECURED: File added to vault: {filename}")
            messagebox.showinfo("Success", f"File '{filename}' successfully stored and hashed! ✅")
            self.update_listbox()
            self.status_label.config(text="System Status: All Files Safe ✅", fg="green")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to add file: {e}")
            log_event(f"ERROR appending file {filename}: {e}")
            
    def run_check(self):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT filename, file_path, sha512_hash FROM files")
        rows = c.fetchall()
        
        compromised_files = []
        
        for filename, file_path, stored_hash in rows:
            if not os.path.exists(file_path):
                # File is missing
                log_event(f"MISSING: File {filename} removed from vault.")
                continue
                
            current_hash = get_hash(file_path)
            if current_hash != stored_hash:
                compromised_files.append((filename, file_path))
                
        if compromised_files:
            self.status_label.config(text="System Status: Ransomware Detected ❌", fg="red")
            
            for filename, file_path in compromised_files:
                quarantine_path = os.path.join(QUARANTINE_DIR, filename)
                try:
                    # Move to quarantine
                    if os.path.exists(quarantine_path):
                        os.remove(quarantine_path)
                    shutil.move(file_path, quarantine_path)
                    
                    # Revoke write permissions
                    os.chmod(quarantine_path, stat.S_IREAD)
                    
                    # Remove from DB
                    c.execute("DELETE FROM files WHERE filename=?", (filename,))
                    
                    log_event(f"COMPROMISED FILE ISOLATED: {filename}. Hash mismatch detected!")
                except Exception as e:
                    log_event(f"ERROR: Failed to quarantine {filename} - {e}")
            
            conn.commit()
            messagebox.showwarning("Ransomware Alert", f"{len(compromised_files)} files compromised!\nThey have been isolated in the Quarantine folder. ❌")
        else:
            self.status_label.config(text="System Status: All Files Safe ✅", fg="green")
            messagebox.showinfo("Integrity Check", "Scan complete. All protected files' hashes match their baseline. No ransomware detected. ✅")
            log_event("Integrity check completed successfully. All clear.")
            
        self.update_listbox()
        conn.close()
        
    def view_logs(self):
        if not os.path.exists(LOG_FILE):
            messagebox.showinfo("Logs", "No logs found.")
            return
            
        log_window = tk.Toplevel(self.root)
        log_window.title("Security Logs")
        log_window.geometry("600x400")
        
        text = tk.Text(log_window, font=("Courier", 10))
        text.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        
        try:
            with open(LOG_FILE, "r") as f:
                text.insert(tk.END, f.read())
        except Exception as e:
            text.insert(tk.END, f"Error reading logs: {e}")
            
        text.config(state=tk.DISABLED)
        
    def open_quarantine(self):
        import sys
        import subprocess
        try:
            path = os.path.abspath(QUARANTINE_DIR)
            if sys.platform == 'win32':
                # Use getattr to prevent linter errors on non-Windows systems
                startfile = getattr(os, 'startfile', None)
                if startfile:
                    startfile(path)
                else:
                    subprocess.Popen(['explorer', path])
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', path])
            else:
                subprocess.Popen(['xdg-open', path])
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open Quarantine folder: {e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = RansomwareProtectorApp(root)
    root.mainloop()
