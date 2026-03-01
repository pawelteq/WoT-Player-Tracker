from .clan_detail import ClanDetail
import fasttext
import os
import sys

# --- Path resolution ---
if getattr(sys, 'frozen', False):
    # If the program is a .exe, look for the data folder next to the .exe file
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # If it's a .py script (in a subdirectory), go one level up to the project root
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

model_path = os.path.join(BASE_DIR, "data", "lid.176.bin")
# -----------------------

print(f"Loading language model from: {model_path}")  # Debug

try:
    model = fasttext.load_model(model_path)
except ValueError as e:
    print(f"❌ ERROR: Cannot load fasttext model! Check if the file exists at: {model_path}")
    raise e

class Language():
    
    def __init__(self):
        pass
        # AI model checks and returns the probability of the clan being Polish

    def get_clan_language(self, clan: "ClanDetail"):
        clan_name = clan.clan_name
        clan_description = clan.clan_description
        
        # AI model checks and returns the probability of the clan being Polish

        clan_name_text = clan_name.replace("\n", " ").replace("\r", " ").strip()
        # Guard against empty string (fasttext may throw an error on empty input)
        if not clan_name_text:
            clan_name_text = "empty"

        if model.predict(clan_name_text)[0][0] == "__label__pl":
            return "pl"

        clan_description = clan_description.replace("\n", " ").replace("\r", " ").strip()
        if not clan_description:
            clan_description = "empty"

        if model.predict(clan_description)[0][0] == "__label__pl":
            return "pl"

        return "en"