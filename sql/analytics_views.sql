
BEGIN;

-- 1. Completed match details

CREATE OR REPLACE VIEW vw_match_details AS
SELECT
    m.match_id,
    m.league_shortcut,
    m.season_start_year,
    m.matchday,
    m.kickoff_utc,
    m.home_team_id,
    h.team_name AS home_team,
    m.away_team_id,
    a.team_name AS away_team,
    m.home_goals_ht,
    m.away_goals_ht,
    m.home_goals_ft,
    m.away_goals_ft,
    m.home_goals_ft + m.away_goals_ft AS total_goals,
    CASE
        WHEN m.home_goals_ft > m.away_goals_ft
            THEN 'Home Win'
        WHEN m.home_goals_ft < m.away_goals_ft
            THEN 'Away Win'
        ELSE 'Draw'
    END AS match_outcome,
    m.attendance,
    m.venue_id,
    v.stadium,
    v.city
FROM fact_match m
LEFT JOIN dim_team h
    ON m.home_team_id = h.team_id
LEFT JOIN dim_team a
    ON m.away_team_id = a.team_id
LEFT JOIN dim_venue v
    ON m.venue_id = v.venue_id
WHERE m.is_finished = TRUE
    AND m.home_goals_ft IS NOT NULL
    AND m.away_goals_ft IS NOT NULL
    AND m.home_goals_ft >= 0
    AND m.away_goals_ft >= 0;


-- 2. Season overview

CREATE OR REPLACE VIEW vw_season_summary AS
SELECT
    league_shortcut,
    season_start_year,
    COUNT(*) AS total_matches,
    SUM(total_goals) AS total_goals,
    ROUND(AVG(total_goals), 2) AS avg_goals_per_match,
    COUNT(*) FILTER (
        WHERE match_outcome = 'Home Win'
    ) AS home_wins,
    COUNT(*) FILTER (
        WHERE match_outcome = 'Away Win'
    ) AS away_wins,
    COUNT(*) FILTER (
        WHERE match_outcome = 'Draw'
    ) AS draws,
    ROUND(AVG(attendance), 2) AS avg_attendance
FROM vw_match_details
GROUP BY league_shortcut, season_start_year;


-- 3. Team match performance

CREATE OR REPLACE VIEW vw_team_match_performance AS
SELECT
    match_id,
    league_shortcut,
    season_start_year,
    matchday,
    home_team_id AS team_id,
    home_team AS team_name,
    'Home' AS location,
    home_goals_ft AS goals_for,
    away_goals_ft AS goals_against,
    CASE
        WHEN home_goals_ft > away_goals_ft THEN 'Win'
        WHEN home_goals_ft = away_goals_ft THEN 'Draw'
        ELSE 'Loss'
    END AS result,
    CASE
        WHEN home_goals_ft > away_goals_ft THEN 3
        WHEN home_goals_ft = away_goals_ft THEN 1
        ELSE 0
    END AS points
FROM vw_match_details

UNION ALL

SELECT
    match_id,
    league_shortcut,
    season_start_year,
    matchday,
    away_team_id,
    away_team,
    'Away',
    away_goals_ft,
    home_goals_ft,
    CASE
        WHEN away_goals_ft > home_goals_ft THEN 'Win'
        WHEN away_goals_ft = home_goals_ft THEN 'Draw'
        ELSE 'Loss'
    END,
    CASE
        WHEN away_goals_ft > home_goals_ft THEN 3
        WHEN away_goals_ft = home_goals_ft THEN 1
        ELSE 0
    END
FROM vw_match_details;


-- 4. League standings

CREATE OR REPLACE VIEW vw_league_standings AS
WITH standings AS (
    SELECT
        league_shortcut,
        season_start_year,
        team_id,
        team_name,
        COUNT(*) AS matches_played,
        COUNT(*) FILTER (
            WHERE result = 'Win'
        ) AS wins,
        COUNT(*) FILTER (
            WHERE result = 'Draw'
        ) AS draws,
        COUNT(*) FILTER (
            WHERE result = 'Loss'
        ) AS losses,
        SUM(goals_for) AS goals_for,
        SUM(goals_against) AS goals_against,
        SUM(goals_for - goals_against) AS goal_difference,
        SUM(points) AS points
    FROM vw_team_match_performance
    GROUP BY
        league_shortcut,
        season_start_year,
        team_id,
        team_name
)
SELECT
    *,
    RANK() OVER (
        PARTITION BY league_shortcut, season_start_year
        ORDER BY
            points DESC,
            goal_difference DESC,
            goals_for DESC
    ) AS league_rank
FROM standings;


-- 5. Home versus away performance

CREATE OR REPLACE VIEW vw_home_away_performance AS
SELECT
    league_shortcut,
    season_start_year,
    team_id,
    team_name,
    location,
    COUNT(*) AS matches_played,
    COUNT(*) FILTER (
        WHERE result = 'Win'
    ) AS wins,
    COUNT(*) FILTER (
        WHERE result = 'Draw'
    ) AS draws,
    COUNT(*) FILTER (
        WHERE result = 'Loss'
    ) AS losses,
    SUM(goals_for) AS goals_scored,
    SUM(goals_against) AS goals_conceded,
    SUM(points) AS points,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE result = 'Win'
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS win_percentage
FROM vw_team_match_performance
GROUP BY
    league_shortcut,
    season_start_year,
    team_id,
    team_name,
    location;


-- 6. Goal event details

CREATE OR REPLACE VIEW vw_goal_details AS
SELECT
    g.goal_id,
    g.match_id,
    m.league_shortcut,
    m.season_start_year,
    m.matchday,
    m.home_team,
    m.away_team,
    g.scorer_id,
    g.scorer_name,
    g.minute,
    g.score_home_after,
    g.score_away_after,
    g.is_penalty,
    g.is_own_goal,
    g.is_overtime,
    CASE
        WHEN g.minute IS NULL THEN 'Unknown'
        WHEN g.minute < 0 OR g.minute > 120
            THEN 'Invalid'
        WHEN g.minute <= 15 THEN '0-15'
        WHEN g.minute <= 30 THEN '16-30'
        WHEN g.minute <= 45 THEN '31-45'
        WHEN g.minute <= 60 THEN '46-60'
        WHEN g.minute <= 75 THEN '61-75'
        WHEN g.minute <= 90 THEN '76-90'
        ELSE '91-120'
    END AS goal_interval
FROM fact_goal g
JOIN vw_match_details m
    ON g.match_id = m.match_id;


-- 7. Goal timing analysis

CREATE OR REPLACE VIEW vw_goal_timing AS
SELECT
    league_shortcut,
    season_start_year,
    goal_interval,
    COUNT(*) AS total_goals,
    COUNT(*) FILTER (
        WHERE is_penalty = TRUE
    ) AS penalty_goals,
    COUNT(*) FILTER (
        WHERE is_own_goal = TRUE
    ) AS own_goals
FROM vw_goal_details
WHERE minute BETWEEN 0 AND 120
GROUP BY
    league_shortcut,
    season_start_year,
    goal_interval;


-- 8. Top goal scorers

CREATE OR REPLACE VIEW vw_top_scorers AS
WITH scorers AS (
    SELECT
        league_shortcut,
        season_start_year,
        scorer_id,
        MAX(scorer_name) AS scorer_name,
        COUNT(*) AS total_goals,
        COUNT(*) FILTER (
            WHERE is_penalty = TRUE
        ) AS penalty_goals,
        COUNT(DISTINCT match_id) AS scoring_matches
    FROM vw_goal_details
    WHERE scorer_id IS NOT NULL
        AND scorer_id > 0
        AND scorer_name IS NOT NULL
        AND TRIM(scorer_name) <> ''
        AND is_own_goal = FALSE
    GROUP BY
        league_shortcut,
        season_start_year,
        scorer_id
)
SELECT
    *,
    DENSE_RANK() OVER (
        PARTITION BY league_shortcut, season_start_year
        ORDER BY total_goals DESC
    ) AS scorer_rank
FROM scorers;


-- 9. Venue analysis

CREATE OR REPLACE VIEW vw_venue_analysis AS
SELECT
    league_shortcut,
    season_start_year,
    venue_id,
    stadium,
    city,
    COUNT(*) AS matches_hosted,
    SUM(total_goals) AS total_goals,
    ROUND(AVG(total_goals), 2) AS avg_goals,
    COUNT(attendance) AS attendance_records,
    SUM(attendance) AS total_reported_attendance,
    ROUND(AVG(attendance), 2) AS avg_attendance
FROM vw_match_details
WHERE venue_id IS NOT NULL
GROUP BY
    league_shortcut,
    season_start_year,
    venue_id,
    stadium,
    city;


-- 10. Match outcome distribution

CREATE OR REPLACE VIEW vw_match_outcomes AS
SELECT
    league_shortcut,
    season_start_year,
    match_outcome,
    COUNT(*) AS match_count,
    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            SUM(COUNT(*)) OVER (
                PARTITION BY
                    league_shortcut,
                    season_start_year
            ),
            0
        ),
        2
    ) AS outcome_percentage
FROM vw_match_details
GROUP BY
    league_shortcut,
    season_start_year,
    match_outcome;

COMMIT;
