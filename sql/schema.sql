CREATE TABLE IF NOT EXISTS dim_league (
    league_shortcut VARCHAR(10) PRIMARY KEY,
    league_name VARCHAR(100) NOT NULL,
    tier SMALLINT NOT NULL CHECK (tier IN (1, 2))
);

CREATE TABLE IF NOT EXISTS dim_team (
    team_id INT PRIMARY KEY,
    team_name VARCHAR(100) NOT NULL,
    short_name VARCHAR(50),
    icon_url VARCHAR(300)
);

CREATE TABLE IF NOT EXISTS dim_venue (
    venue_id INT PRIMARY KEY,
    city VARCHAR(100),
    stadium VARCHAR(150)
);

CREATE TABLE IF NOT EXISTS fact_match (
    match_id INT PRIMARY KEY,
    league_shortcut VARCHAR(10) REFERENCES dim_league,
    season_start_year SMALLINT NOT NULL,
    matchday SMALLINT NOT NULL CHECK (matchday BETWEEN 1 AND 34),
    kickoff_utc TIMESTAMPTZ NOT NULL,
    home_team_id INT REFERENCES dim_team,
    away_team_id INT REFERENCES dim_team,
    home_goals_ht SMALLINT CHECK (home_goals_ht >= 0),
    away_goals_ht SMALLINT CHECK (away_goals_ht >= 0),
    home_goals_ft SMALLINT CHECK (home_goals_ft >= 0),
    away_goals_ft SMALLINT CHECK (away_goals_ft >= 0),
    is_finished BOOLEAN NOT NULL,
    attendance INT,
    venue_id INT REFERENCES dim_venue,
    last_update_utc TIMESTAMPTZ,
    CHECK (home_team_id <> away_team_id),
    UNIQUE (
        league_shortcut,
        season_start_year,
        home_team_id,
        away_team_id
    )
);

CREATE TABLE IF NOT EXISTS fact_goal (
    goal_id INT PRIMARY KEY,
    match_id INT REFERENCES fact_match,
    minute SMALLINT,
    scorer_id INT,
    scorer_name VARCHAR(100),
    score_home_after SMALLINT,
    score_away_after SMALLINT,
    is_penalty BOOLEAN NOT NULL,
    is_own_goal BOOLEAN NOT NULL,
    is_overtime BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pipeline_step VARCHAR(100) NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    status VARCHAR(20) NOT NULL
        CHECK (status IN ('RUNNING','SUCCESS','FAILED')),
    rows_extracted INT,
    rows_loaded INT,
    watermark TEXT,
    error_message TEXT
);

CREATE TABLE IF NOT EXISTS dq_results (
    check_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id BIGINT REFERENCES etl_run_log(run_id),
    rule_name VARCHAR(150) NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    severity VARCHAR(10) NOT NULL
        CHECK (severity IN ('ERROR','WARN')),
    passed BOOLEAN NOT NULL,
    failed_rows INT NOT NULL DEFAULT 0,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT now()
);