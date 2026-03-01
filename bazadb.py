import sqlite3
import json
import threading
import atexit
import signal
import sys
import os
import datetime

class Database:
    def __init__(self):
        if getattr(sys, 'frozen', False):
            # If the program is compiled (frozen), BASE_DIR is the directory of the .exe file
            BASE_DIR = os.path.dirname(sys.executable)
        else:
            # If the program is running as a .py script, BASE_DIR is the script's directory
            BASE_DIR = os.path.dirname(os.path.abspath(__file__))

        self.DB_PATH = os.path.join(BASE_DIR, "data", "wotdb.db")

        # Ensure the data directory exists
        if not os.path.exists(os.path.dirname(self.DB_PATH)):
            os.makedirs(os.path.dirname(self.DB_PATH))
            
        print(f"📂 Connecting to database: {self.DB_PATH}")

        self.conn = sqlite3.connect(self.DB_PATH, check_same_thread=False)
        self.lock = threading.Lock()
        self.buffer = []
        self.buffer_limit = 25

        # Automatic flush on program exit
        atexit.register(self.flush_buffer)
        signal.signal(signal.SIGINT, self._handle_exit)

        # Create tables
        with self.conn:
            c = self.conn.cursor()
            c.execute("CREATE TABLE IF NOT EXISTS players_ids (player_id INTEGER PRIMARY KEY, date TEXT DEFAULT (date('now')))")
            c.execute("CREATE TABLE IF NOT EXISTS clans (clan_id INTEGER PRIMARY KEY, clan_language TEXT)")
            c.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    player_id INTEGER PRIMARY KEY,
                    nickname TEXT,
                    wn8 REAL,
                    language CHAR(2),
                    total_battles INTEGER,
                    win_rate REAL,
                    tw INTEGER,
                    data JSON,
                    tanks_ids TEXT,
                    date TEXT DEFAULT (date('now'))
                )
            """)
            
            # Add indexes to improve query performance
            c.execute("CREATE INDEX IF NOT EXISTS idx_players_wn8 ON players(wn8)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_players_language ON players(language)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_players_win_rate ON players(win_rate)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_players_total_battles ON players(total_battles)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_players_tw ON players(tw)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_players_date ON players(date)")
            
            # Migrations (safe to run even on a fresh database)
            c.execute("PRAGMA table_info(players)")
            columns = [row[1] for row in c.fetchall()]
            
            if 'date' not in columns:
                c.execute("ALTER TABLE players ADD COLUMN date TEXT")
            
            if 'tanks_ids' not in columns:
                print("➕ Adding column 'tanks_ids'...")
                c.execute("ALTER TABLE players ADD COLUMN tanks_ids TEXT")

            # Delete old records (older than 5 days)
            self._delete_old_players()
            
        self.players = []

    # --- Simple writes ---

    def save_player(self, p):
        with self.lock, self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO players_ids (player_id) VALUES (?)",
                (p["player_id"],)
            )

    def delete_player(self, player_id):
        with self.lock, self.conn:
            self.conn.execute("DELETE FROM players_ids WHERE player_id = ?", (player_id,))

    # --- Reads ---

    def get_all_players(self):
        with self.lock:
            c = self.conn.cursor()
            c.execute("SELECT player_id FROM players_ids")
            return [row[0] for row in c.fetchall()]

    def get_all_details_player(self):
        with self.lock:
            c = self.conn.cursor()
            c.execute("SELECT player_id FROM players")
            return [row[0] for row in c.fetchall()]
        
    def get_all_wn8_player(self):
        with self.lock:
            c = self.conn.cursor()
            c.execute("SELECT wn8 FROM players")
            return [row[0] for row in c.fetchall()]

    def get_all_polish_player(self):
        with self.lock:
            c = self.conn.cursor()
            c.execute("SELECT player_id FROM players WHERE language = 'pl'")
            return [row[0] for row in c.fetchall()]

    def get_all_polish_clans(self):
        with self.lock:
            c = self.conn.cursor()
            c.execute("SELECT * FROM clans WHERE clan_language = 'pl'")
            rows = c.fetchall()
            return [{"clan_id": r[0], "clan_language": r[1]} for r in rows] if rows else []
        
    def get_all_clans(self):
        with self.lock:
            c = self.conn.cursor()
            c.execute("SELECT * FROM clans")
            rows = c.fetchall()
            return [{"clan_id": r[0], "clan_language": r[1]} for r in rows] if rows else []    

    # --- Clan writes ---

    def save_clan(self, p):
        try:
            with self.lock, self.conn:
                self.conn.execute("""
                    INSERT OR REPLACE INTO clans (clan_id, clan_language)
                    VALUES (?, ?)
                """, (p["clan_id"], p["clan_language"]))
        except Exception as e:
            print("[DEBUG] ❌ Error saving to database:", e)

    # --- Buffered player writes ---

    def save_player_detail(self, player_data: dict):
        """Save a single player to the write buffer."""
        from datetime import datetime
        today_date = datetime.now().strftime('%Y-%m-%d')
        
        # Ensure tanks_ids is a JSON string
        tanks_ids_json = player_data.get("tanks_ids")
        if isinstance(tanks_ids_json, list):
            tanks_ids_json = json.dumps(tanks_ids_json)
        
        # If tanks_ids is missing (None), insert empty JSON list "[]"
        if not tanks_ids_json:
            tanks_ids_json = "[]"

        with self.lock:
            self.buffer.append((
                player_data["player_id"],
                player_data["nickname"],
                player_data["wn8"],
                player_data["language"],
                player_data["total_battles"],
                player_data["win_rate"],
                player_data["tw"],
                json.dumps(player_data["data"], ensure_ascii=False),
                tanks_ids_json,
                today_date
            ))

        if len(self.buffer) >= self.buffer_limit:
            self.flush_buffer()

    def flush_buffer(self):
        """Writes the buffered batch to the database."""
        with self.lock:
            if not self.buffer:
                return
            try:
                cur = self.conn.cursor()
                cur.execute("BEGIN TRANSACTION;")
                cur.executemany("""
                    INSERT OR REPLACE INTO players
                    (player_id, nickname, wn8, language, total_battles, win_rate, tw, data, tanks_ids, date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, self.buffer)
                self.conn.commit()
                print(f"✅ Saved {len(self.buffer)} players.")
                self.buffer.clear()
            except Exception as e:
                print(f"❌ Error saving batch: {e}")
                self.conn.rollback()

    # --- Shutdown and cleanup ---

    def close(self):
        self.flush_buffer()
        self.conn.close()

    def hard_reset(self):
        """WARNING: This function completely deletes the database file!"""
        print(f"\n⚠️  STARTING DATABASE RESET PROCEDURE...")
        
        # 1. Flush any remaining data
        self.flush_buffer()
        
        # 2. Close the connection
        try:
            self.conn.close()
            print("🔌 Database connection closed.")
        except Exception as e:
            print(f"⚠️ Error while closing: {e}")

        # 3. Delete the file
        if os.path.exists(self.DB_PATH):
            try:
                os.remove(self.DB_PATH)
                print(f"🗑️  Database file deleted: {self.DB_PATH}")
                print("✨ Restart the program to create a fresh database.")
            except PermissionError:
                print("❌ Error: File is in use by another process. Close all instances of the program!")
            except Exception as e:
                print(f"❌ Failed to delete file: {e}")
        else:
            print("ℹ️  Database file does not exist, nothing to delete.")

    def _handle_exit(self, sig, frame):
        print("\n💾 Shutting down — saving remaining data...")
        self.flush_buffer()
        sys.exit(0)

    def _delete_old_players(self):
        """Deletes players older than 5 days."""
        try:
            c = self.conn.cursor()
            c.execute("DELETE FROM players WHERE date < date('now', '-5 days')")
            deleted_count = c.rowcount
            if deleted_count > 0:
                print(f"🗑️ Deleted {deleted_count} old records (older than 5 days)")
            c.execute("DELETE FROM players_ids WHERE player_id NOT IN (SELECT player_id FROM players)")
            self.conn.commit()
        except Exception as e:
            print(f"⚠️ Error deleting old records: {e}")


if __name__ == "__main__":
    print("--- DATABASE TOOL ---")
    db = Database()
    
    print("\nWhat would you like to do?")
    print("1. Check number of players")
    print("2. 🧨 HARD RESET (Delete entire database)")
    
    choice = input("\nSelect option (1/2): ").strip()
    
    if choice == "1":
        print(f"Number of player IDs: {len(db.get_all_players())}")
        print(f"Number of full profiles: {len(db.get_all_details_player())}")
    
    elif choice == "2":
        confirmation = input("⚠️ Are you sure you want to delete the entire database? (type 'yes'): ")
        if confirmation.lower() == "yes":
            db.hard_reset()
        else:
            print("Cancelled.")