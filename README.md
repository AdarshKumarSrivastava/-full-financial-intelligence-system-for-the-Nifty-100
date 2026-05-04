# B100 Intelligence - Nifty 100 Financial Analytics

A full-stack financial intelligence system for India's top 100 publicly listed companies.

## 🚀 Features
- **Stream A**: Professional analytics dashboards (connect your Power BI to the PostgreSQL warehouse).
- **Stream B**: Automated ETL pipelines and ML-based financial health scoring.
- **Stream C**: Django REST API and interactive web dashboard.

## 🛠 Tech Stack
- **Backend**: Django 4.2, Django REST Framework, Celery, Redis
- **Database**: PostgreSQL 15 (Star Schema)
- **ETL/ML**: Python 3.11, Pandas, SQLAlchemy, Scikit-learn
- **Frontend**: HTML5, Vanilla CSS, Chart.js
- **DevOps**: Docker, Docker Compose

## 🏁 Getting Started

### 1. Prerequisites
- Docker & Docker Compose
- Python 3.11+ (if running scripts locally)

### 2. Setup
1. Clone the repository.
2. Place your `scriptticker.sql` data dump in the root directory.
3. Start the infrastructure:
   ```bash
   docker-compose up -d --build
   ```

### 3. Data Ingestion
Run the ETL scripts in order:
```bash
# Extract raw data from SQL dump
python etl/01_extract_from_mysql.py

# Clean and transform data
python etl/02_clean_and_transform.py

# Load into PostgreSQL warehouse
python etl/03_load_to_warehouse.py

# Generate ML health scores
python etl/04_ml_scoring.py
```

### 4. Access
- **Web Dashboard**: [http://localhost:8000](http://localhost:8000)
- **API Documentation**: [http://localhost:8000/api/docs/](http://localhost:8000/api/docs/)
- **Admin Panel**: [http://localhost:8000/admin/](http://localhost:8000/admin/)

## 📊 Star Schema Design
The project uses a dimensional modeling approach:
- **Dimensions**: `dim_company`, `dim_year`, `dim_sector`, `dim_health_label`
- **Facts**: `fact_profit_loss`, `fact_balance_sheet`, `fact_cash_flow`, `fact_analysis`, `fact_ml_scores`
