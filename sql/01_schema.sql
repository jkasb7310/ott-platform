-- ============================================================
-- OTT Platform Content Analysis — Schema
-- Normalizes the raw Netflix titles CSV (which has comma-
-- separated cast/genre/country fields) into proper relational
-- tables so we can run real SQL analysis (joins, window
-- functions, aggregates) instead of string-parsing every query.
-- ============================================================

DROP TABLE IF EXISTS title_genres CASCADE;
DROP TABLE IF EXISTS title_cast CASCADE;
DROP TABLE IF EXISTS title_countries CASCADE;
DROP TABLE IF EXISTS titles CASCADE;

CREATE TABLE titles (
    show_id        TEXT PRIMARY KEY,
    type            TEXT NOT NULL,          -- 'Movie' or 'TV Show'
    title           TEXT NOT NULL,
    director        TEXT,
    date_added      DATE,
    release_year    INTEGER,
    rating          TEXT,                   -- content rating, e.g. TV-MA, PG-13
    duration        TEXT,                   -- raw duration string ("90 min" / "3 Seasons")
    duration_minutes INTEGER,               -- parsed, NULL for TV shows
    duration_seasons INTEGER,               -- parsed, NULL for movies
    description     TEXT
);

-- One row per (title, country) — a title can be a co-production
CREATE TABLE title_countries (
    show_id     TEXT REFERENCES titles(show_id) ON DELETE CASCADE,
    country     TEXT NOT NULL,
    PRIMARY KEY (show_id, country)
);

-- One row per (title, cast member)
CREATE TABLE title_cast (
    show_id     TEXT REFERENCES titles(show_id) ON DELETE CASCADE,
    actor_name  TEXT NOT NULL,
    PRIMARY KEY (show_id, actor_name)
);

-- One row per (title, genre) — listed_in in the raw data
CREATE TABLE title_genres (
    show_id     TEXT REFERENCES titles(show_id) ON DELETE CASCADE,
    genre       TEXT NOT NULL,
    PRIMARY KEY (show_id, genre)
);

CREATE INDEX idx_title_countries_country ON title_countries(country);
CREATE INDEX idx_title_cast_actor ON title_cast(actor_name);
CREATE INDEX idx_title_genres_genre ON title_genres(genre);
CREATE INDEX idx_titles_release_year ON titles(release_year);
CREATE INDEX idx_titles_type ON titles(type);
