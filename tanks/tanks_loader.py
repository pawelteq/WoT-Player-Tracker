import json
import sys
import os
from .tank import Tank

class Tanks:
    def __init__(self):
        self.tanks = []

        # --- Path resolution ---
        # Check if the program is running as a frozen .exe
        if getattr(sys, 'frozen', False):
            # Path to the directory containing the .exe file
            BASE_DIR = os.path.dirname(sys.executable)
        else:
            # Path for .py script.
            # We need to go up from the 'tanks' subfolder to the project root.
            # abspath(__file__) -> .../tanks/tanks_loader.py
            # dirname          -> .../tanks/
            # dirname(dirname) -> .../ (project root)
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        # Build full paths to data files
        tanks_path = os.path.join(BASE_DIR, "data", "tanks.json")
        exp_path = os.path.join(BASE_DIR, "data", "exp_wn8.json")
        # --- End of path resolution ---

        # === Load data from files (using full paths) ===
        try:
            with open(tanks_path, "r", encoding="utf-8") as f:
                tanks_data = json.load(f)

            with open(exp_path, "r", encoding="utf-8") as f:
                exp_data = json.load(f)
        except FileNotFoundError as e:
            # Helps diagnose the error if files are not where expected
            print(f"❌ ERROR: Data file not found!\nLooked in: {e.filename}")
            raise e

        # === Build an expected values map for fast lookup ===
        exp_map = {tank["IDNum"]: tank for tank in exp_data["data"]}

        # === Handle both list and dict data formats ===
        data_section = tanks_data["data"]

        # If it's a dict — use .values()
        if isinstance(data_section, dict):
            iterable = data_section.values()
        else:
            iterable = data_section

        # === Main loop ===
        for res in iterable:
            if not isinstance(res, dict):
                # print("⚠️ Skipping invalid entry:", res)  # Optionally silenced
                continue

            tank = Tank()
            tank.set_tank_id(res.get("tank_id"))
            tank.set_short_name(res.get("short_name"))
            tank.set_tier(res.get("tier"))

            # Match tank_id to exp_wn8 expected values
            exp = exp_map.get(res.get("tank_id"))
            if exp:
                tank.set_expDef(exp["expDef"])
                tank.set_expFrag(exp["expFrag"])
                tank.set_expDamage(exp["expDamage"])
                tank.set_expSpot(exp["expSpot"])
                tank.set_expWinRate(exp["expWinRate"])

            self.tanks.append(tank)
    
    def get_tank_by_id(self, tank_id):
        for tank in self.tanks:
            if tank.tank_id == tank_id:
                return tank
        return None

TANKS_CASHE = Tanks()