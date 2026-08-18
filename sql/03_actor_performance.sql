-- ============================================================
-- Actor performance evaluation
-- "Performance" here = catalogue footprint: volume, genre range,
-- and recency of work, since the dataset has no box-office/
-- viewership figures attached to individual actors.
-- ============================================================

-- A) Most prolific actors on the platform
SELECT
    actor_name,
    COUNT(*) AS title_count
FROM title_cast
GROUP BY actor_name
ORDER BY title_count DESC
LIMIT 15;

-- B) Genre range per actor (versatility) — actors with 5+ titles,
--    ranked by how many distinct genres they've worked across
SELECT
    tca.actor_name,
    COUNT(DISTINCT tca.show_id)      AS title_count,
    COUNT(DISTINCT tg.genre)         AS distinct_genres,
    ROUND(COUNT(DISTINCT tg.genre)::numeric / COUNT(DISTINCT tca.show_id), 2) AS genre_versatility_ratio
FROM title_cast tca
JOIN title_genres tg ON tg.show_id = tca.show_id
GROUP BY tca.actor_name
HAVING COUNT(DISTINCT tca.show_id) >= 5
ORDER BY distinct_genres DESC, title_count DESC
LIMIT 15;

-- C) Most active actors in recent releases (last 5 catalogue years)
WITH recent_cutoff AS (
    SELECT MAX(release_year) - 4 AS cutoff FROM titles
)
SELECT
    tca.actor_name,
    COUNT(*) AS recent_title_count
FROM title_cast tca
JOIN titles t ON t.show_id = tca.show_id
CROSS JOIN recent_cutoff
WHERE t.release_year >= recent_cutoff.cutoff
GROUP BY tca.actor_name
ORDER BY recent_title_count DESC
LIMIT 15;
