import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue
from threading import Thread
from tanks.wn8 import Wn8, Tank_Stats
from tanks.tanks_loader import TANKS_CASHE
from clans.jezyk_gracza import JezykGracza
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import time

def get_with_retry(url, retries=3, backoff=2):
    """Safely fetch data from an API with automatic retry on failure."""
    session = requests.Session()
    retry_strategy = Retry(
        total=retries,
        backoff_factor=backoff,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    try:
        response = session.get(url, timeout=10)
        return response
    except Exception as e:
        print(f"❌ Error fetching {url}: {e}")
        return None


class Statistics_Players:
    def __init__(self, db, player_id=None, time_limit=999999999999999999):
        self.time_limit = time_limit
        self.db = db
        self.queue = Queue()
        self.stop_signal = object()  # special sentinel to signal worker termination

        self.already_saved = db.get_all_details_player()
        if player_id:
            self.players = player_id
        else:
            self.players = self.db.get_all_players()
            self.players_to_check = set(self.players) - set(self.already_saved)

    def start(self, *, max_workers: int = 10, per_task_timeout_s: float = 60.0):
        """
        Soft limit: at most `max_workers` concurrent tasks; new ones only before the deadline.
        Prevents thousands of buffered Futures in the executor queue.
        """

        writer_thread = Thread(target=self.db_writer)
        writer_thread.start()

        start_ts = time.monotonic()
        deadline = start_ts + self.time_limit
        print(f"⏱️ Deadline in {self.time_limit}s (mono={deadline:.3f})")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            inflight: set = set()
            players_iter = iter(self.players_to_check)

            # Seed the initial batch up to max_workers
            while len(inflight) < max_workers:
                if time.monotonic() > deadline:
                    break
                try:
                    pid = next(players_iter)
                except StopIteration:
                    break
                fut = executor.submit(self.analyze_single_player, pid)
                inflight.add(fut)

            # Main loop: maintain concurrency ceiling
            while inflight:
                try:
                    # Wait briefly; if nothing finishes, check deadline and continue
                    for finished in as_completed(inflight, timeout=per_task_timeout_s):
                        inflight.remove(finished)
                        try:
                            finished.result(timeout=0)
                        except Exception as e:
                            print(f"❌ Error/timeout analyzing player: {e}")

                        # After each completed task, try to add a new one (before deadline)
                        if time.monotonic() <= deadline:
                            try:
                                pid = next(players_iter)
                            except StopIteration:
                                continue
                            fut = executor.submit(self.analyze_single_player, pid)
                            inflight.add(fut)
                    # If the for loop ends naturally, continue to next cycle
                except TimeoutError:
                    # No task finished within per_task_timeout_s — check deadline and keep waiting
                    if time.monotonic() > deadline:
                        # Stop adding new tasks; wait for in-flight ones to finish
                        pass

        self.queue.put(self.stop_signal)
        writer_thread.join()
        print("✅ All data saved.")

    def db_writer(self):
        """Worker thread that writes player data to the database in batches."""
        batch = []
        while True:
            item = self.queue.get()
            if item is self.stop_signal:
                break
            batch.append(item)

            # Write every 20 records
            if len(batch) >= 20:
                self._commit_batch(batch)
                batch = []

        # Write any remaining records
        if batch:
            self._commit_batch(batch)

    def _commit_batch(self, batch):
        for player_data in batch:
            self.db.save_player_detail(player_data)
        self.db.flush_buffer()
        print(f"💾 Saved batch of {len(batch)} players.")

    def analyze_single_player(self, player_id):
        """Analyzes a single player and pushes the result to the queue."""
        r = get_with_retry(
            f"https://api.worldoftanks.eu/wot/tanks/stats/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&account_id={player_id}"
        )
        if r.status_code != 200:
            print(f"❌ HTTP error {r.text} for player {player_id}")
            return 

        data = r.json().get("data", {})
        if not data or str(player_id) not in data:
            print(data, " no data for player", player_id)
            return
        player_tanks = data.get(str(player_id))

        if not player_tanks:  # None or empty list
            print(f"⚠️ Player {player_id} has no tank data — skipped")
            return

        tanks = {}
        tanks_ids = []
        wn8_total = total_battles = total_tanks = total_wins = total_tw = 0

        Wn8.reset_overall()

        for tank in data[str(player_id)]:
            tank_id = tank["tank_id"]
            tanks_ids.append(tank_id)
            if tank_id in [16913]:
                continue

            battles = tank["all"]["battles"]
            if battles == 0:
                continue
            
            dpg = tank["all"]["damage_dealt"] / battles
            wins = tank["all"]["wins"]
            winratio = wins / battles
            tw = tank["stronghold_defense"]["battles"] 

            tank_info = TANKS_CASHE.get_tank_by_id(tank_id)
            if tank_info is None:
                continue
            
            wn8 = Wn8(tank_info, Tank_Stats(tank))

            tanks[tank_id] = {
                "tank_name": tank_info.short_name,
                "dpg": round(dpg, 2),
                "winratio": round(winratio, 2),
                "wn8": round(wn8.wn8, 2),
            }

            wn8_total += wn8.get_wn8() * battles
            total_battles += battles
            total_tanks += 1
            total_tw += tw
            total_wins += wins

        overall_wn8 = wn8.get_overall_wn8()
        player_language = JezykGracza(player_id, self.db)
        player_data = {
            "player_id": player_id,
            "nickname": player_language.nickname,
            "wn8": round(overall_wn8, 2),
            "language": player_language.language,
            "total_battles": total_battles,
            "win_rate": round((total_wins / total_battles) * 100, 2) if total_battles > 0 else 0,
            "tw": tw,
            "data": tanks,
            "tanks_ids": tanks_ids
        }

        # Push result to the queue
        self.queue.put(player_data)
        print(f"🧠 Analyzed {player_data['nickname']} ({player_id}) wn8 {player_data['wn8']} – queue +1")
