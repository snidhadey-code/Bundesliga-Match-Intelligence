
# Bundesliga Match Intelligence
## Data Quality Report

### 1. Objective
This report documents data validation, missing values,
anomalies and data quality checks performed during the
ETL pipeline.

### 2. Dataset Overview

| Dataset | Records |
|---|---:|
| Raw JSON files | 32 |
| Teams | 55 |
| Venues | 274 |
| Matches | 9792 |
| Goal records | 27983 |

### 3. Data Extraction
- All 32 raw JSON files were retrieved.
- Expected match records: 9792.
- Extracted match records: 9792.
- Extraction completeness: 100%.

### 4. Data Transformation
- Structured raw API responses into relational datasets.
- Separated team, venue, match and goal information.
- Identified missing match results.
- Preserved missing values without inventing scores.
- Recorded transformation issues for further inspection.

### 5. Database Loading
All four transformed datasets were successfully loaded
into PostgreSQL.

### 6. Data Quality Findings

| Quality Check | Result |
|---|---:|
| Total goal records | 27983 |
| Missing goal minutes | 3361 |
| Negative goal scores | 0 |
| Records with missing score information | 1 |
| Invalid goal minutes | 1 |

### 7. Identified Anomaly
- Goal ID: 4441
- Recorded minute: 901
- Issue: Goal minute outside the validation range.
- Possible explanation: Incorrect stoppage-time encoding.
- Treatment: Preserve the original record and exclude
  the invalid minute from goal timing analysis.

### 8. Missing Value Treatment
- Missing goal minutes remain NULL.
- Missing score information remains NULL.
- Missing values must not be replaced with arbitrary
  zero values.
- Timing-based analysis should use valid minute values.
- Match outcome analysis should use verified final scores.

### 9. Data Quality Recommendations
- Implement automated validation checks.
- Monitor missing values across future ETL runs.
- Validate primary and foreign key integrity.
- Check for duplicate records.
- Reconcile match scores with goal events.
- Maintain an audit trail of detected anomalies.

### 10. Conclusion
Data extraction, transformation and database loading
were completed successfully.

Identified data quality limitations are documented.
Further automated validation and analytical filtering
are required before final dashboard deployment.
