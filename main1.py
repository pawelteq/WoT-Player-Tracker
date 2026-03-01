from analysis.statistics_players import Statistics_Players
import bazadb

from tomato.players import Players

if __name__ == "__main__":
    
    db = bazadb.Database()
    db._delete_old_players()
    gracze = Players(db)
    #analiza = Statistics_Players(db)
    #analiza.start()