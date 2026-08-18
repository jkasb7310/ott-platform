-- ============================================================
-- Audience preference patterns & distribution
-- Uses content-rating mix, genre trends over time, and catalogue
-- growth as proxies for what audiences are being served.
-- ============================================================

-- A) Content rating distribution (audience segment proxy: kids/family vs mature)
SELECT
    rating,
    COUNT(*) AS title_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_catalogue
FROM titles
WHERE rating IS NOT NULL
GROUP BY rating
ORDER BY title_count DESC;

-- B) Catalogue growth by year added (platform expansion trend)
SELECT
    EXTRACT(YEAR FROM date_added) AS year_added,
    COUNT(*) AS titles_added,
    COUNT(*) FILTER (WHERE type = 'Movie')   AS movies_added,
    COUNT(*) FILTER (WHERE type = 'TV Show') AS tv_shows_added
FROM titles
WHERE date_added IS NOT NULL
GROUP BY year_added
ORDER BY year_added;

-- C) Genre popularity trend — is a genre's share of the catalogue
--    growing or shrinking release-year over release-year?
WITH yearly_genre AS (
    SELECT
        t.release_year,
        tg.genre,
        COUNT(*) AS genre_count,
        SUM(COUNT(*)) OVER (PARTITION BY t.release_year) AS year_total
    FROM titles t
    JOIN title_genres tg ON tg.show_id = t.show_id
    WHERE t.release_year >= 2015
    GROUP BY t.release_year, tg.genre
)
SELECT
    release_year,
    genre,
    genre_count,
    ROUND(100.0 * genre_count / year_total, 2) AS pct_share_that_year
FROM yearly_genre
WHERE genre IN ('International Movies', 'Dramas', 'Comedies', 'Documentaries', 'Action & Adventure')
ORDER BY genre, release_year;
