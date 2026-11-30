import sqlite3, pandas as pd, streamlit as st
st.set_page_config(page_title="IPL Analytics", layout="wide")
con = sqlite3.connect("ipl.db")
q = lambda s, p=(): pd.read_sql(s, con, params=p)
st.title("🏏 IPL Dashboard (2008–2024)")

seasons = q("SELECT DISTINCT season FROM matches ORDER BY season").season.tolist()
teams = q("SELECT DISTINCT batting_team t FROM deliveries ORDER BY t").t.tolist()
sel_s = st.sidebar.multiselect("Season", seasons, default=seasons)
sel_t = st.sidebar.multiselect("Team", teams, default=teams)
min_balls = st.sidebar.slider("Min balls faced (strike-rate)", 50, 1000, 200, 50)
if not sel_s or not sel_t: st.warning("Select at least one season and team."); st.stop()
ph = lambda l: ",".join("?"*len(l))
F = f"m.season IN ({ph(sel_s)}) AND d.batting_team IN ({ph(sel_t)})"
P = tuple(sel_s)+tuple(sel_t)

t1, t2, t3 = st.tabs(["Batters", "Bowlers", "Venues"])
with t1:
    bat = q(f"""SELECT d.batter, SUM(d.batsman_runs) runs,
      SUM(CASE WHEN d.extras_type='wides' THEN 0 ELSE 1 END) balls,
      SUM(CASE WHEN d.player_dismissed=d.batter THEN 1 ELSE 0 END) outs
      FROM deliveries d JOIN matches m ON m.match_id=d.match_id WHERE {F} GROUP BY d.batter""", P)
    bat["strike_rate"] = (100*bat.runs/bat.balls).round(2)
    bat["average"] = (bat.runs/bat.outs.where(bat.outs > 0)).round(2)
    a, b = st.columns(2)
    a.subheader("Top run scorers"); top = bat.nlargest(15, "runs"); a.bar_chart(top.set_index("batter").runs); a.dataframe(top, hide_index=True)
    b.subheader(f"Best strike rate (min {min_balls} balls)"); sr = bat[bat.balls >= min_balls].nlargest(15, "strike_rate")
    b.bar_chart(sr.set_index("batter").strike_rate); b.dataframe(sr, hide_index=True)
    st.subheader("Each batter's best season (correlated subquery)")
    st.dataframe(q("""SELECT b.batter, b.season, b.runs FROM (
        SELECT d.batter, m.season, SUM(d.batsman_runs) runs FROM deliveries d JOIN matches m ON m.match_id=d.match_id
        GROUP BY d.batter, m.season) b
        WHERE b.runs=(SELECT MAX(x.runs) FROM (SELECT d.batter, m.season, SUM(d.batsman_runs) runs
        FROM deliveries d JOIN matches m ON m.match_id=d.match_id GROUP BY d.batter, m.season) x WHERE x.batter=b.batter)
        ORDER BY b.runs DESC LIMIT 25"""), hide_index=True)
with t2:
    G = f"m.season IN ({ph(sel_s)}) AND d.bowling_team IN ({ph(sel_t)})"
    bw = q(f"""SELECT d.bowler,
      SUM(CASE WHEN d.is_wicket=1 AND d.dismissal_kind NOT IN ('run out','retired hurt','retired out','obstructing the field') THEN 1 ELSE 0 END) wickets,
      SUM(CASE WHEN d.extras_type IN ('wides','noballs') THEN 0 ELSE 1 END) balls,
      SUM(d.total_runs - CASE WHEN d.extras_type IN ('byes','legbyes') THEN d.extra_runs ELSE 0 END) runs
      FROM deliveries d JOIN matches m ON m.match_id=d.match_id WHERE {G} GROUP BY d.bowler""", P)
    bw["economy"] = (6*bw.runs/bw.balls).round(2)
    st.subheader("Top wicket takers"); tw = bw.nlargest(15, "wickets"); st.bar_chart(tw.set_index("bowler").wickets); st.dataframe(tw, hide_index=True)
    st.subheader("Best economy (min 120 balls)"); st.dataframe(bw[bw.balls >= 120].nsmallest(15, "economy"), hide_index=True)
with t3:
    v = q(f"""SELECT m.venue, COUNT(DISTINCT m.match_id) matches,
      ROUND(1.0*SUM(d.total_runs)/NULLIF(SUM(d.is_wicket),0),2) runs_per_wicket,
      ROUND(6.0*SUM(d.total_runs)/SUM(CASE WHEN d.extras_type IN ('wides','noballs') THEN 0 ELSE 1 END),2) run_rate
      FROM deliveries d JOIN matches m ON m.match_id=d.match_id WHERE m.season IN ({ph(sel_s)})
      GROUP BY m.venue HAVING matches>=5 ORDER BY runs_per_wicket DESC""", tuple(sel_s))
    lg = v.runs_per_wicket.mean(); v["verdict"] = v.runs_per_wicket.apply(lambda x: "Batting-friendly" if x > lg else "Bowling-friendly")
    st.bar_chart(v.set_index("venue").runs_per_wicket); st.dataframe(v, hide_index=True)
