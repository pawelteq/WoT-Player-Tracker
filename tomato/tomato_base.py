import requests
import datetime
import os
import time

class Tomato:
    def __init__(self):
        self.battles = 100_000
        self.n = 1
        self.url = f"https://api.tomato.gg/api/server/top-battles"

class Battles(Tomato):
    def __init__(self):
        super().__init__()
        self.date = datetime.datetime.now().strftime("%Y-%m-%d")
        self.file_name = f"data/arenas_{self.date}.txt"
        os.makedirs("data", exist_ok=True)

        # If a file with arena IDs exists - load it
        if os.path.exists(self.file_name):
            with open(self.file_name, "r") as f:
                self.data = [line.strip() for line in f.readlines()]
        else:
            # Fetch data from tomato.gg
            r = requests.get(self.url, params={
                'page': '0',
                'battleType': 'random',
                'pageSize': str(self.battles),
                'sortBy': 'damage',
                'sortDirection': 'desc',
                'days': '1',
                'server': 'eu',
                'platoon': 'in-and-outside-platoon',
                'spawn': 'all',
                'won': 'all',
            }, headers={
                'accept': '*/*',
                'accept-language': 'pl-PL,pl;q=0.8',
                'origin': 'https://tomato.gg',
                'priority': 'u=1, i',
                'referer': 'https://tomato.gg/',
                'sec-ch-ua': '"Not:A-Brand";v="99", "Brave";v="145", "Chromium";v="145"',
                'sec-ch-ua-mobile': '?1',
                'sec-ch-ua-platform': '"Android"',
                'sec-fetch-dest': 'empty',
                'sec-fetch-mode': 'cors',
                'sec-fetch-site': 'same-site',
                'sec-gpc': '1',
                'user-agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Mobile Safari/537.36',
                'x-req-id': '324fa1e0daada9ac',
                # WARNING: This token expires regularly — update it manually from browser DevTools
                'x-session-ref': '5736ebd0b9d4e09a7f1bc2d397c7e4987f25f49994fedec550229895839ffcc57d26e8d195f9f8986b25f89a97fee3951c7fc281bb9590990a7c9881eacb9d9e0b2ac5d4edc991c85376c2d7bc9eca95547ec086edc8c89a037c92d7bb989f940b2e90d2ea99cacf0a7bc0d2e99acdcd56',
            })
            if r.status_code == 200:
                data = r.json()
                self.data = data.get("data", [])
            else:
                print(f"Error fetching data from tomato.gg: {r.status_code}")
                self.data = []

class Arens(Battles):
    def __init__(self):
        super().__init__()
        self.ArenaId = []

        if os.path.exists(self.file_name):
            # Load existing arenas from file
            with open(self.file_name, "r") as f:
                self.ArenaId = [line.strip() for line in f.readlines()]
        else:
            # No file exists — extract arena IDs from fetched data and save them
            self.ArenaId = [str(arena["arena_id"]) for arena in self.data if "arena_id" in arena]
            
            self.ArenaId = list(set(self.ArenaId))  # Deduplicate arena IDs
        
            with open(self.file_name, "w") as f:
                for arena_id in self.ArenaId:
                    f.write(f"{arena_id}\n")

        print(f"Loaded {len(self.ArenaId)} arenas from file {self.file_name}")
