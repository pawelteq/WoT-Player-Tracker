import requests
class ClanDetail():
    def __init__(self, clan_id):
        self.clan_id = clan_id
        self.clan_name = self.get_clan_name()
        self.clan_tag = self.get_clan_tag()
        self.clan_members = self.get_clan_members()
        self.clan_description = self.get_clan_description()

    def get_clan_name(self):
        r = requests.get(f"https://api.worldoftanks.eu/wot/clans/info/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&clan_id={self.clan_id}")
        if r.status_code == 200:
            data = r.json()
            clan_name = data['data'][str(self.clan_id)]['name']
            return clan_name
            
    def get_clan_tag(self):
        r = requests.get(f"https://api.worldoftanks.eu/wot/clans/info/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&clan_id={self.clan_id}")
        if r.status_code == 200:
            data = r.json()
            tag = data['data'][str(self.clan_id)]['tag']
            return tag
        
    def get_clan_members(self):
        r = requests.get(f"https://api.worldoftanks.eu/wot/clans/info/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&clan_id={self.clan_id}")
        if r.status_code == 200:
            data = r.json()
            members = data['data'][str(self.clan_id)]['members']
            if members == None:
                members = []
            res = []
            for member in members:
                res.append(member['account_name'])
            return res
        
    def get_clan_description(self):
        r = requests.get(f"https://api.worldoftanks.eu/wot/clans/info/?application_id=0903ef2aa0fccc780e70adde33c1d6b7&clan_id={self.clan_id}")
        if r.status_code == 200:
            data = r.json()
            description = data['data'][str(self.clan_id)]['description']
            return description