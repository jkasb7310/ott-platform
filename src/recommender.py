"""
recommender.py
Content-based recommendation engine for the OTT catalogue.

Approach
--------
Netflix's public catalogue data has no user/ratings history, so
collaborative filtering isn't an honest option here without inventing
synthetic user data. Instead this builds a content-based recommender:

  1. Pull each title's genres, cast, director, type, and description
     back out of Postgres (SQL does the joins + aggregation).
  2. Combine them into one "content soup" per title.
  3. Vectorize with TF-IDF and rank other titles by cosine similarity.

This mirrors what production content-based recommenders (e.g. early
Netflix/YouTube "more like this" rails) do before any watch-history
signal is layered on top.

Usage:
    python src/recommender.py "Stranger Things"
    python src/recommender.py --evaluate
"""
import sys
import argparse
import pandas as pd
from sqlalchemy import create_engine
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DB_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/ott_analysis"

FEATURE_QUERY = """
SELECT
    t.show_id,
    t.title,
    t.type,
    t.release_year,
    COALESCE(t.director, '') AS director,
    COALESCE(t.description, '') AS description,
    COALESCE(string_agg(DISTINCT tg.genre, ' '), '') AS genres,
    COALESCE(string_agg(DISTINCT tca.actor_name, ' '), '') AS cast_list
FROM titles t
LEFT JOIN title_genres tg ON tg.show_id = t.show_id
LEFT JOIN title_cast tca ON tca.show_id = t.show_id
GROUP BY t.show_id, t.title, t.type, t.release_year, t.director, t.description
"""


def build_content_soup(row):
    # Weight genres and director more heavily than free-text description
    # by repeating them — a cheap but effective trick for TF-IDF similarity.
    genre_tokens = row["genres"].replace(" ", "").replace(",", " ")
    director_tokens = row["director"].replace(" ", "")
    cast_tokens = " ".join(row["cast_list"].split(",")).replace(" ", "")
    return " ".join([
        (genre_tokens + " ") * 3,
        (director_tokens + " ") * 2,
        cast_tokens,
        row["description"],
    ])


class ContentRecommender:
    def __init__(self, db_url=DB_URL):
        engine = create_engine(db_url)
        self.df = pd.read_sql(FEATURE_QUERY, engine)
        self.df["soup"] = self.df.apply(build_content_soup, axis=1)

        self.vectorizer = TfidfVectorizer(stop_words="english", max_features=20000)
        self.tfidf_matrix = self.vectorizer.fit_transform(self.df["soup"])

        self.title_to_idx = pd.Series(self.df.index, index=self.df["title"].str.lower())

    def recommend(self, title, top_n=10):
        key = title.lower().strip()
        if key not in self.title_to_idx:
            matches = self.df[self.df["title"].str.lower().str.contains(key, na=False)]
            if matches.empty:
                raise ValueError(f"No title found matching '{title}'")
            idx = matches.index[0]
        else:
            idx = self.title_to_idx[key]
            if isinstance(idx, pd.Series):  # duplicate titles
                idx = idx.iloc[0]

        sims = cosine_similarity(self.tfidf_matrix[idx], self.tfidf_matrix).flatten()
        similar_idx = sims.argsort()[::-1]
        similar_idx = [i for i in similar_idx if i != idx][:top_n]

        result = self.df.loc[similar_idx, ["title", "type", "release_year", "genres"]].copy()
        result["similarity"] = sims[similar_idx].round(3)
        return result.reset_index(drop=True)

    def evaluate_genre_precision(self, sample_size=200, top_n=10, seed=42):
        """
        Sanity-check metric: for a random sample of titles, what fraction
        of each title's top-N recommendations share at least one genre
        with the source title? This is a simple, honest proxy metric
        given we have no click/watch data to compute true precision@k against.
        """
        sample = self.df.sample(min(sample_size, len(self.df)), random_state=seed)
        hits, total = 0, 0
        for _, row in sample.iterrows():
            source_genres = set(row["genres"].split())
            if not source_genres:
                continue
            recs = self.recommend(row["title"], top_n=top_n)
            for _, rec in recs.iterrows():
                total += 1
                if source_genres & set(rec["genres"].split()):
                    hits += 1
        return hits / total if total else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("title", nargs="?", help="Title to get recommendations for")
    parser.add_argument("--top_n", type=int, default=10)
    parser.add_argument("--evaluate", action="store_true", help="Run the genre-overlap precision check")
    args = parser.parse_args()

    engine_wrapper = ContentRecommender()

    if args.evaluate:
        precision = engine_wrapper.evaluate_genre_precision()
        print(f"Genre-overlap precision@10 across sample: {precision:.2%}")
        return

    if not args.title:
        parser.error("Provide a title, or use --evaluate")

    recs = engine_wrapper.recommend(args.title, top_n=args.top_n)
    print(f"\nBecause you watched: {args.title}\n")
    print(recs.to_string(index=False))


if __name__ == "__main__":
    main()
