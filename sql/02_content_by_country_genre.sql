-- ============================================================
-- Content production ranking by country and genre
-- Uses window functions (RANK) to answer:
--   "Within each country, which genres dominate its catalogue?"
-- ============================================================

-- A) Top 5 producing countries overall
SELECT country, COUNT(*) AS title_count
FROM title_countries
GROUP BY country
ORDER BY title_count DESC
LIMIT 5;

-- B) Rank genres within each country by title count
--    (RANK() lets ties share a rank, unlike ROW_NUMBER())
WITH country_genre_counts AS (
    SELECT
        tc.country,
        tg.genre,
        COUNT(*) AS title_count
    FROM title_countries tc
    JOIN title_genres tg ON tg.show_id = tc.show_id
    GROUP BY tc.country, tg.genre
),
ranked AS (
    SELECT
        country,
        genre,
        title_count,
        RANK() OVER (PARTITION BY country ORDER BY title_count DESC) AS genre_rank
    FROM country_genre_counts
)
SELECT country, genre, title_count, genre_rank
FROM ranked
WHERE genre_rank <= 3
  AND country IN ('United States', 'India', 'United Kingdom', 'Japan', 'South Korea')
ORDER BY country, genre_rank;

-- C) Movie vs TV Show split by country (top 10 countries)
SELECT
    tc.country,
    COUNT(*) FILTER (WHERE t.type = 'Movie')   AS movies,
    COUNT(*) FILTER (WHERE t.type = 'TV Show') AS tv_shows,
    COUNT(*) AS total
FROM title_countries tc
JOIN titles t ON t.show_id = tc.show_id
GROUP BY tc.country
ORDER BY total DESC
LIMIT 10;
