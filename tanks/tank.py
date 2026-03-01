class Tank():
    def __init__(self):
        self.tank_id = None
        self.short_name = None
        self.tier = None
        self.expDef = None
        self.expFrag = None
        self.expDamage = None
        self.expSpot = None
        self.expWinRate = None

    def set_tank_id(self, tank_id):
        self.tank_id = tank_id

    def set_short_name(self, short_name):
        self.short_name = short_name
    
    def set_tier(self, tier):
        self.tier = tier
    
    def set_expDef(self, expDef):
        self.expDef = expDef

    def set_expFrag(self, expFrag):
        self.expFrag = expFrag

    def set_expDamage(self, expDamage):
        self.expDamage = expDamage

    def set_expSpot(self, expSpot):
        self.expSpot = expSpot

    def set_expWinRate(self, expWinRate):
        self.expWinRate = expWinRate

    def get_tank_id(self):
        return self.tank_id
    
    def get_short_name(self):
        return self.short_name

    def get_tier(self):
        return self.tier
    
    def get_expDef(self):
        return self.expDef
    
    def get_expFrag(self):
        return self.expFrag
    
    def get_expDamage(self):
        return self.expDamage
    
    def get_expSpot(self):
        return self.expSpot
    
    def get_expWinRate(self):
        return self.expWinRate