# IPL Analytics (2008–2024)
Most valuable batters/bowlers per season + batting vs bowling venues. SQLite + SQL + Streamlit.

## Run
1. Dataset (IPL 2008–2019, from the Kaggle IPL dataset) is already in `data/`. For newer data, replace the two CSVs with the Kaggle 2008-2024 version; the loader handles both schemas.
2. `pip install -r requirements.txt`
3. `python build_db.py`  (creates `ipl.db`, tables linked by `match_id`)
4. `streamlit run app.py`

`sql/queries.sql` has the SQL: correlated subquery (best season), HAVING min-balls strike-rate board, JOIN-based venue analysis.
