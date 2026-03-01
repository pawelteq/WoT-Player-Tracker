from .tank import Tank

class Tank_Stats():
    def __init__(self, tank):
        self.tank_id = tank["tank_id"]
        self.battles = tank["all"]["battles"]
        self.damage_dealt = tank["all"]["damage_dealt"]
        self.frags = tank["all"]["frags"]
        self.spots = tank["all"]["spotted"]
        self.defense = tank["all"]["dropped_capture_points"]
        self.wins = tank["all"]["wins"]

    def get_tank_id(self):
        return self.tank_id
    
    def get_battles(self):  
        return self.battles
    
    def get_damage_dealt(self):
        return self.damage_dealt
    
    def get_frags(self):
        return self.frags
    
    def get_spots(self):
        return self.spots
    
    def get_defense(self):
        return self.defense
    
    def get_wins(self):
        return self.wins

class Wn8:
    # --- CLASS-LEVEL ACCUMULATORS (public) FOR "OVERVIEW" WN8 ---
    # raw stat sums
    S_battles = 0
    S_damage  = 0
    S_frags   = 0
    S_spots   = 0
    S_def     = 0
    S_wins    = 0
    # expected values weighted by battles (numerator; divided by S_battles at the end)
    E_damage_w = 0.0
    E_frags_w  = 0.0
    E_spots_w  = 0.0
    E_def_w    = 0.0
    E_wr_w     = 0.0  # in %

    def __init__(self, tank: "Tank", stats: "Tank_Stats"):
        # Validate expected values
        if not all([
            tank.get_expDamage(),
            tank.get_expFrag(),
            tank.get_expSpot(),
            tank.get_expDef(),
            tank.get_expWinRate()
        ]):
            self.wn8 = 0.0
            return

        battles = stats.get_battles()
        if battles == 0:
            self.wn8 = 0.0
            return

        # --- PER-TANK WN8 (for the tank table) ---
        avg_dmg  = stats.get_damage_dealt() / battles
        avg_frag = stats.get_frags()         / battles
        avg_spot = stats.get_spots()         / battles
        avg_def  = stats.get_defense()       / battles
        wr_pct   = (stats.get_wins() / battles) * 100.0

        rDAMAGE = avg_dmg  / tank.get_expDamage()
        rFRAG   = avg_frag / tank.get_expFrag()
        rSPOT   = avg_spot / tank.get_expSpot()
        rDEF    = avg_def  / tank.get_expDef()
        rWIN    = wr_pct   / tank.get_expWinRate()  # both sides in %

        # WN8 corrections
        rDAMAGEc = max(0.0, (rDAMAGE - 0.22) / (1 - 0.22))
        rFRAGc   = max(0.0, min(rDAMAGEc + 0.2, (rFRAG - 0.12) / (1 - 0.12)))
        rSPOTc   = max(0.0, min(rDAMAGEc + 0.1, (rSPOT - 0.38) / (1 - 0.38)))
        rDEFc    = max(0.0, min(rDAMAGEc + 0.1, (rDEF  - 0.10) / (1 - 0.10)))
        rWINc    = max(0.0, (rWIN - 0.71) / (1 - 0.71))

        wn8 = (
            980 * rDAMAGEc +
            210 * rDAMAGEc * rFRAGc +
            155 * rFRAGc * rSPOTc +
            75  * rDEFc   * rFRAGc +
            145 * min(1.8, rWINc)
        )
        self.wn8 = wn8

        # --- UPDATE CLASS-LEVEL SUMS FOR "OVERVIEW" WN8 ---
        # raw sums
        Wn8.S_battles += battles
        Wn8.S_damage  += stats.get_damage_dealt()
        Wn8.S_frags   += stats.get_frags()
        Wn8.S_spots   += stats.get_spots()
        Wn8.S_def     += stats.get_defense()
        Wn8.S_wins    += stats.get_wins()

        # expected values weighted by battles
        Wn8.E_damage_w += tank.get_expDamage()  * battles
        Wn8.E_frags_w  += tank.get_expFrag()    * battles
        Wn8.E_spots_w  += tank.get_expSpot()    * battles
        Wn8.E_def_w    += tank.get_expDef()     * battles
        Wn8.E_wr_w     += tank.get_expWinRate() * battles  # in %

        # --- REFLECT CURRENT CLASS SUMS INTO INSTANCE FIELDS (public) ---
        # (for access via self.* without touching Wn8.*)
        self.S_battles = Wn8.S_battles
        self.S_damage  = Wn8.S_damage
        self.S_frags   = Wn8.S_frags
        self.S_spots   = Wn8.S_spots
        self.S_def     = Wn8.S_def
        self.S_wins    = Wn8.S_wins

        self.E_damage_w = Wn8.E_damage_w
        self.E_frags_w  = Wn8.E_frags_w
        self.E_spots_w  = Wn8.E_spots_w
        self.E_def_w    = Wn8.E_def_w
        self.E_wr_w     = Wn8.E_wr_w
        
    @classmethod
    def reset_overall(cls):
        cls.S_battles = 0
        cls.S_damage  = 0
        cls.S_frags   = 0
        cls.S_spots   = 0
        cls.S_def     = 0
        cls.S_wins    = 0

        cls.E_damage_w = 0.0
        cls.E_frags_w  = 0.0
        cls.E_spots_w  = 0.0
        cls.E_def_w    = 0.0
        cls.E_wr_w     = 0.0

    def get_wn8(self):
        return self.wn8

    def get_overall_wn8(self):
        """
        "Overview" WN8 computed from raw stat SUMS:
        - take sums (S_*),
        - compute per-battle averages,
        - expected values are battle-weighted averages (E_*_w / S_battles),
        - plug into the standard WN8 formula.
        """
        if Wn8.S_battles == 0:
            return 0.0

        # Per-battle averages from sums
        avg_dmg  = Wn8.S_damage / Wn8.S_battles
        avg_frag = Wn8.S_frags  / Wn8.S_battles
        avg_spot = Wn8.S_spots  / Wn8.S_battles
        avg_def  = Wn8.S_def    / Wn8.S_battles
        wr_pct   = (Wn8.S_wins  / Wn8.S_battles) * 100.0

        # Battle-weighted expected averages
        exp_dmg  = Wn8.E_damage_w / Wn8.S_battles
        exp_frag = Wn8.E_frags_w  / Wn8.S_battles
        exp_spot = Wn8.E_spots_w  / Wn8.S_battles
        exp_def  = Wn8.E_def_w    / Wn8.S_battles
        exp_wr   = Wn8.E_wr_w     / Wn8.S_battles  # %

        # rX ratios
        rDAMAGE = (avg_dmg  / exp_dmg)  if exp_dmg  else 0.0
        rFRAG   = (avg_frag / exp_frag) if exp_frag else 0.0
        rSPOT   = (avg_spot / exp_spot) if exp_spot else 0.0
        rDEF    = (avg_def  / exp_def)  if exp_def  else 0.0
        rWIN    = (wr_pct   / exp_wr)   if exp_wr   else 0.0

        rDAMAGEc = max(0.0, (rDAMAGE - 0.22) / (1 - 0.22))
        rFRAGc   = max(0.0, min(rDAMAGEc + 0.2, (rFRAG - 0.12) / (1 - 0.12)))
        rSPOTc   = max(0.0, min(rDAMAGEc + 0.1, (rSPOT - 0.38) / (1 - 0.38)))
        rDEFc    = max(0.0, min(rDAMAGEc + 0.1, (rDEF  - 0.10) / (1 - 0.10)))
        rWINc    = max(0.0, (rWIN - 0.71) / (1 - 0.71))

        wn8_overview = (
            980 * rDAMAGEc +
            210 * rDAMAGEc * rFRAGc +
            155 * rFRAGc * rSPOTc +
            75  * rDEFc   * rFRAGc +
            145 * min(1.8, rWINc)
        )
        return wn8_overview
