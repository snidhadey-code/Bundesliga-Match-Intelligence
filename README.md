# ⚽ Bundesliga Match Intelligence

An end-to-end football analytics and machine learning platform designed to analyse Bundesliga and 2. Bundesliga match data, evaluate team and player performance, and predict match outcomes.

## Project Overview

This capstone project integrates data engineering, PostgreSQL, exploratory data analysis, interactive visualisation and machine learning into a unified football intelligence platform.

## Key Statistics

| Metric | Value |
|---|---:|
| Total Matches | 9,792 |
| Total Goals | 28,506 |
| Goals per Match | 2.91 |
| Average Attendance | 31,949 |
| Leagues | 2 |
| Dashboard Modules | 10 |

## Project Objectives

- Extract and process historical football match data.
- Build a structured relational database.
- Implement automated ETL pipelines.
- Perform data validation and quality checks.
- Analyse team, player and stadium performance.
- Visualise historical football trends.
- Predict match outcomes using machine learning.
- Deploy an interactive analytics application.

## Technology Stack

- Python
- PostgreSQL
- SQL
- Pandas
- NumPy
- Streamlit
- Plotly
- Scikit-learn
- Joblib
- Git and GitHub
- Streamlit Community Cloud

## Data Engineering Architecture

Football API
→ Raw JSON Data
→ Data Transformation
→ Data Validation
→ PostgreSQL Database
→ SQL Analytical Views
→ CSV Exports
→ Streamlit Dashboard and ML Prediction

## Dashboard Modules

1. Executive Overview
2. League Standings
3. Team Intelligence
4. Match Explorer
5. Player Analytics
6. Goal Analysis
7. Home vs Away
8. Stadium Analytics
9. Data Quality
10. Match Prediction

## Machine Learning

The match prediction module uses historical team performance and engineered features to estimate football match outcomes.

The platform includes:

- Trained prediction model
- Model feature configuration
- Feature importance analysis
- Latest team statistics
- Model evaluation metrics
- Interactive match prediction

Predictions are statistical estimates and do not guarantee actual match results.

## Database and Analytics

The PostgreSQL database supports structured football analytics through relational tables and SQL views.

Analytical views include:

- vw_goal_details
- vw_goal_timing
- vw_home_away_performance
- vw_league_standings
- vw_match_details
- vw_match_outcomes
- vw_season_summary
- vw_team_match_performance
- vw_top_scorers
- vw_venue_analysis

## Project Structure

    Bundesliga-Match-Intelligence/
    ├── data/
    │   ├── raw/
    │   ├── processed/
    │   └── analytics/
    ├── docs/
    ├── models/
    ├── sql/
    ├── src/
    │   ├── extract/
    │   ├── transform/
    │   ├── load/
    │   ├── validate/
    │   ├── db_connection.py
    │   ├── prediction.py
    │   └── train_model.py
    ├── app.py
    ├── requirements.txt
    ├── .gitignore
    └── README.md

## Data Quality

The project incorporates data validation and quality monitoring to improve the reliability of analytical results.

Data quality documentation is available in the docs directory.

## Installation and Local Execution

Clone the repository:

    git clone https://github.com/snidhadey-code/Bundesliga-Match-Intelligence.git

Navigate to the project directory:

    cd Bundesliga-Match-Intelligence

Install dependencies:

    python -m pip install -r requirements.txt

Run the Streamlit application:

    python -m streamlit run app.py

Select CSV mode to explore the dashboard without configuring PostgreSQL.

PostgreSQL mode requires a configured database and appropriate environment variables.

Database credentials are excluded from version control.

## Deployment

The application is deployed using Streamlit Community Cloud.

The cloud application supports CSV-based analytics without requiring access to the local PostgreSQL database.

## GitHub Repository

https://github.com/snidhadey-code/Bundesliga-Match-Intelligence

## Future Enhancements

- Automated data refresh
- Cloud-hosted PostgreSQL database
- Advanced predictive modelling
- Live match analytics
- Additional football leagues
- Enhanced player performance metrics

## Skills Demonstrated

- Data Engineering
- ETL Pipeline Development
- Database Management
- SQL Analytics
- Exploratory Data Analysis
- Data Visualisation
- Machine Learning
- Application Development
- Cloud Deployment
- Version Control

## Author

**Snigdha Dey**

Data Analytics Capstone Project | 2026

## Conclusion

Bundesliga Match Intelligence demonstrates the complete data analytics lifecycle, from raw data extraction and database engineering to interactive business intelligence and machine learning-based predictions.

