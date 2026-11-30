"""Load matches.csv + deliveries.csv into SQLite as two related tables (match_id link).
Handles old (2008-2019) and new (2008-2024) Kaggle schemas."""
import sqlite3, pandas as pd
m, d = pd.read_csv("data/matches.csv"), pd.read_csv("data/deliveries.csv")
m = m.rename(columns={"id": "match_id", "Season": "season"})
m["season"] = m["season"].astype(str).str.replace("IPL-", "", regex=False)
d = d.rename(columns={"batsman": "batter"})
if "is_super_over" in d.columns:                      # keep regular innings only
    d = d[d["is_super_over"] == 0]
if "extras_type" not in d.columns:                    # derive from old-style columns
    d["extras_type"] = None
    for col, name in [("legbye_runs", "legbyes"), ("bye_runs", "byes"), ("noball_runs", "noballs"), ("wide_runs", "wides")]:
        d.loc[d[col] > 0, "extras_type"] = name
if "is_wicket" not in d.columns:
    d["is_wicket"] = d["player_dismissed"].notna().astype(int)
con = sqlite3.connect("ipl.db")
m.to_sql("matches", con, if_exists="replace", index=False)
d.to_sql("deliveries", con, if_exists="replace", index=False)
con.executescript("""
CREATE UNIQUE INDEX IF NOT EXISTS ix_m ON matches(match_id);
CREATE INDEX IF NOT EXISTS ix_d ON deliveries(match_id);
CREATE INDEX IF NOT EXISTS ix_db ON deliveries(batter);
""")
con.commit(); print("ipl.db ready:", len(m), "matches,", len(d), "deliveries")
