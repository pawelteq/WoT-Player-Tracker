import requests

from .language import Language
from .clan_detail import ClanDetail

class JezykGracza():
    def __init__(self, player_id, db):
        self.player_id = player_id
        self.db = db
        self.clans = self.get_clans()
        self.nickname = self.get_nickname()
        self.language = self.get_language_player()
        
    def get_clans(self):
        res = set()
        r = requests.get(f"https://api.worldoftanks.eu/wot/clans/memberhistory/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&account_id={self.player_id}")
        if r.status_code == 200:
            data = r.json()
            clans = data['data'][str(self.player_id)]
            for clan in clans:
                res.add(clan['clan_id'])
        return res 
    
    def get_nickname(self):
        r = requests.get(f"https://api.worldoftanks.eu/wot/account/info/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&account_id={self.player_id}")
        if r.status_code == 200:
            data = r.json()
            nickname = data['data'][str(self.player_id)]['nickname']
            return nickname
    
    def get_language_player(self):
        lang = Language()

        # 1. Fetch all clans from the database once
        all_clans_list = self.db.get_all_clans()
        if all_clans_list is None:
            all_clans_list = []

        clans_in_db = {c['clan_id']: c['clan_language'] for c in all_clans_list}

        # Counters
        polish_clans_count = 0
        total_clans_count = 0
        first_player_language = None
        
        # 3. Iterate over the player's clans
        for clan_id in self.clans:
            if not clan_id:
                continue

            total_clans_count += 1
            clan_language = None

            # 4. Check the database first
            if clan_id in clans_in_db:
                clan_language = clans_in_db[clan_id]
            else:
                # 5. Fetch from API if not in database
                try:
                    print(f"[Log] Fetching clan data from API for clan: {clan_id}")
                    clan_details = ClanDetail(clan_id)
                    clan_language = lang.get_clan_language(clan_details)

                    if clan_language:
                        self.db.save_clan({
                            "clan_id": clan_id,
                            "clan_language": clan_language
                        })
                        clans_in_db[clan_id] = clan_language
                except Exception as e:
                    print(f"API error for clan {clan_id}: {e}")
                    clan_language = "n/a"
                    clans_in_db[clan_id] = "n/a"

            # 6. Count and language logic
            if clan_language == "pl":
                polish_clans_count += 1
            
            # Remember the first language in case the player is not Polish
            if first_player_language is None and clan_language != "n/a":
                first_player_language = clan_language

        # 7. Final decision after checking all clans
        if total_clans_count > 0:
            # Calculate percentage of Polish clans
            polish_percent = (polish_clans_count / total_clans_count) * 100
            
            if polish_percent >= 50:
                return "pl"
        
        # If Polish percentage didn't reach 50%, return first encountered language or default 'en'
        return first_player_language if first_player_language else "en"