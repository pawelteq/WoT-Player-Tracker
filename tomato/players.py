import requests
import time
import os
from .tomato_base import Arens
from analysis.statistics_players import Statistics_Players

class Players(Arens):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.error_file = "data\\error.txt"
        self.PlayerId = set()

        last_failed = self.load_last_failed()
        print("Last arena with error:", last_failed)

        # Determine where to resume from
        start_index = 0
        if last_failed and last_failed in self.ArenaId:
            start_index = self.ArenaId.index(last_failed)
            percent = (start_index / len(self.ArenaId)) * 100
            print(f"Resuming from index: {start_index}/{len(self.ArenaId)} ({percent:.2f}%) arena_id: {last_failed}")

        self.process_arenas(start_index)

    def load_last_failed(self):
        if os.path.exists(self.error_file):
            with open(self.error_file, "r") as f:
                return f.read().strip()
        return None

    def process_arenas(self, start_index=0):
        for index, arena_id in enumerate(self.ArenaId[start_index:], start=start_index):
            print(f"[{index+1}/{len(self.ArenaId)}] Processing arena_id: {arena_id}")
            r = requests.get(f"https://api.tomato.gg/api/player/battle-detail/{arena_id}")

            if r.status_code == 200:
                data = r.json()
                for player in data.get("players", []):
                    if player.get("clan") is None:
                        pid = player.get("player_id")
                        if pid and pid not in self.PlayerId:
                            self.PlayerId.add(pid)
                            self.db.save_player({"player_id": pid})
            elif r.status_code == 429:
                with open(self.error_file, "w") as f:
                    f.write(str(arena_id))
                print("⏳ Rate limit exceeded — waiting 5 minutes...")

                # During the 300-second wait, analyze already collected players, then resume fetching arenas
                analysis = Statistics_Players(self.db, time_limit=300)
                analysis.start()
                ### 
                return self.process_arenas(index)  # resume from the failed arena
            else:
                print(f"HTTP error {r.status_code} for arena_id: {arena_id}")
                with open(self.error_file, "w") as f:
                    f.write(str(arena_id))
                time.sleep(10)
