"""
load_data.py
Cleans the raw Netflix titles CSV and loads it into the normalized
PostgreSQL schema (titles / title_countries / title_cast / title_genres).

Usage:
    python src/load_data.py
"""
import re
import pandas as pd
from sqlalchemy import create_engine, text

DB_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/ott_analysis"
CSV_PATH = "data/netflix_titles.csv"


def parse_duration(row):
    """Split the raw duration string into minutes (movies) or seasons (TV shows)."""
    if pd.isna(row["duration"]):
        return pd.Series([None, None])
    m = re.search(r"(\d+)", row["duration"])
    if not m:
        return pd.Series([None, None])
    num = int(m.group(1))
    if row["type"] == "Movie":
        return pd.Series([num, None])
    return pd.Series([None, num])


def split_list(value):
    """Turn a comma-separated string into a clean list of trimmed values."""
    if pd.isna(value) or not str(value).strip():
        return []
    return [v.strip() for v in str(value).split(",") if v.strip()]


def main():
    df = pd.read_csv(CSV_PATH)
    print(f"Loaded raw CSV: {len(df)} rows, {df.shape[1]} columns "
          f"(~{df.shape[0] * df.shape[1]:,} datapoints)")

    # Parse date_added into a real date; bad/blank rows become NULL
    df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")

    df[["duration_minutes", "duration_seasons"]] = df.apply(parse_duration, axis=1)

    titles = df[[
        "show_id", "type", "title", "director", "date_added",
        "release_year", "rating", "duration", "duration_minutes",
        "duration_seasons", "description"
    ]].copy()

    countries_rows = []
    cast_rows = []
    genres_rows = []
    for _, row in df.iterrows():
        for c in split_list(row.get("country")):
            countries_rows.append((row["show_id"], c))
        for a in split_list(row.get("cast")):
            cast_rows.append((row["show_id"], a))
        for g in split_list(row.get("listed_in")):
            genres_rows.append((row["show_id"], g))

    countries_df = pd.DataFrame(countries_rows, columns=["show_id", "country"]).drop_duplicates()
    cast_df = pd.DataFrame(cast_rows, columns=["show_id", "actor_name"]).drop_duplicates()
    genres_df = pd.DataFrame(genres_rows, columns=["show_id", "genre"]).drop_duplicates()

    engine = create_engine(DB_URL)
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE title_genres, title_cast, title_countries, titles CASCADE"))
        titles.to_sql("titles", conn, if_exists="append", index=False)
        countries_df.to_sql("title_countries", conn, if_exists="append", index=False)
        cast_df.to_sql("title_cast", conn, if_exists="append", index=False)
        genres_df.to_sql("title_genres", conn, if_exists="append", index=False)

    print(f"Loaded {len(titles)} titles, {len(countries_df)} title-country rows, "
          f"{len(cast_df)} title-cast rows, {len(genres_df)} title-genre rows.")


if __name__ == "__main__":
    main()
