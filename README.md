# OTT Platform Content Analysis + Recommendation Engine

End-to-end SQL-based content analysis of a major streaming platform's catalogue,
extended with a content-based recommendation engine.

## Dataset

Netflix titles catalogue — 7,787 titles × 12 raw fields (~93K datapoints),
normalized into a relational schema (`titles`, `title_countries`, `title_cast`,
`title_genres`) so genre/cast/country fields (originally comma-separated strings)
can be properly joined and aggregated in SQL.

## Project structure

```
├── data/                          # raw CSV
├── sql/
│   ├── 01_schema.sql              # normalized schema + indexes
│   ├── 02_content_by_country_genre.sql
│   ├── 03_actor_performance.sql
│   └── 04_audience_preference_patterns.sql
├── src/
│   ├── load_data.py                # CSV -> Postgres ETL
│   └── recommender.py              # content-based recommendation engine
├── requirements.txt
└── README.md
```

## Setup

```bash
createdb ott_analysis
psql -d ott_analysis -f sql/01_schema.sql
pip install -r requirements.txt
python src/load_data.py
```

## 1. SQL analysis

**Content production by country & genre** — window functions (`RANK() OVER
(PARTITION BY ...)`) surface each country's dominant genres, e.g. India skews
Drama/International Movies, South Korea and Japan skew TV formats
(International TV Shows, Anime, Korean TV Shows).

**Actor performance** — beyond raw title counts, a genre-versatility ratio
(distinct genres ÷ titles) flags actors with the broadest range rather than
just the most credits.

**Audience preference patterns** — content-rating distribution (mature content
TV-MA is ~37% of the catalogue) and year-over-year genre share show which
content categories are growing vs. shrinking.

Run any file directly, e.g.:
```bash
psql -d ott_analysis -f sql/02_content_by_country_genre.sql
```

## 2. Recommendation engine

Approach: **content-based filtering** (not collaborative filtering) — the
public catalogue data has no user/watch-history, so collaborative filtering
would need fabricated interaction data. Instead:

1. SQL pulls each title's genres, cast, director, and description via joins.
2. Features are combined into one text "soup" per title (genres and director
   weighted higher than free-text description).
3. TF-IDF vectorization + cosine similarity ranks the most similar titles.

```bash
python src/recommender.py "Stranger Things" --top_n 8
```
```
Because you watched: Stranger Things

                         title    type  release_year                                          genres  similarity
                   Nightflyers TV Show          2018      TV Horror TV Mysteries TV Sci-Fi & Fantasy       0.641
                         Helix TV Show          2015      TV Horror TV Mysteries TV Sci-Fi & Fantasy       0.606
Chilling Adventures of Sabrina TV Show          2020      TV Horror TV Mysteries TV Sci-Fi & Fantasy       0.600
                        The OA TV Show          2019      TV Dramas TV Mysteries TV Sci-Fi & Fantasy       0.255
```

**Evaluation.** With no click/watch data available, true precision@k can't be
computed — so the engine is scored on a genre-overlap proxy: across a random
sample of titles, what fraction of each title's top-10 recommendations share
at least one genre with the source title.

```bash
python src/recommender.py --evaluate
# Genre-overlap precision@10 across sample: 98.7%
```

## Tech stack

PostgreSQL · Python (pandas, SQLAlchemy, scikit-learn) · TF-IDF / cosine similarity
