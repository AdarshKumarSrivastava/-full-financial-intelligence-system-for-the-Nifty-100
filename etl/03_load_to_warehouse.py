import pandas as pd
from sqlalchemy import create_engine, text
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def load_to_postgres(clean_dir, db_url):
    """
    Loads clean CSV data into the PostgreSQL star-schema warehouse.
    """
    engine = create_engine(db_url)
    
    # Tables to load in order (Dimensions first, then Facts)
    tables = {
        'dim_company': 'companies.csv',
        'fact_profit_loss': 'profitandloss.csv',
        'fact_balance_sheet': 'balancesheet.csv',
        'fact_cash_flow': 'cashflow.csv',
        'fact_analysis': 'analysis.csv',
        'fact_pros_cons': 'prosandcons.csv'
    }

    try:
        with engine.connect() as conn:
            logging.info("Connected to database.")
            
            # 1. Load Dimensions
            # We'll need to handle dim_year separately if we want a dedicated table
            # For now, we'll populate dim_company
            if 'dim_company' in tables:
                df = pd.read_csv(os.path.join(clean_dir, tables['dim_company']))
                # Filter to match schema columns
                schema_cols = [
                    'symbol', 'company_name', 'sector', 'sub_sector', 
                    'company_logo', 'website', 'nse_url', 'bse_url', 
                    'face_value', 'book_value', 'about_company'
                ]
                # Ensure all columns exist
                for col in schema_cols:
                    if col not in df.columns:
                        df[col] = None
                
                df[schema_cols].to_sql('dim_company', engine, if_exists='append', index=False, method='multi')
                logging.info(f"Loaded {len(df)} rows into dim_company")

            # 2. Load Years into dim_year (collected from all financial tables)
            years = set()
            for fact_file in ['profitandloss.csv', 'balancesheet.csv', 'cashflow.csv']:
                f_path = os.path.join(clean_dir, fact_file)
                if os.path.exists(f_path):
                    f_df = pd.read_csv(f_path)
                    if 'year_label' in f_df.columns:
                        # Standardize and add to set
                        for _, row in f_df.drop_duplicates('year_label').iterrows():
                            years.add((row['year_label'], row.get('fiscal_year'), row.get('sort_order'), row.get('is_ttm')))

            if years:
                year_df = pd.DataFrame(list(years), columns=['year_label', 'fiscal_year', 'sort_order', 'is_ttm'])
                year_df.to_sql('dim_year', engine, if_exists='append', index=False, method='multi')
                logging.info(f"Loaded {len(year_df)} rows into dim_year")

            # 3. Load Facts
            fact_mappings = {
                'fact_profit_loss': 'profitandloss.csv',
                'fact_balance_sheet': 'balancesheet.csv',
                'fact_cash_flow': 'cashflow.csv',
                'fact_analysis': 'analysis.csv'
            }

            for table, filename in fact_mappings.items():
                path = os.path.join(clean_dir, filename)
                if os.path.exists(path):
                    df = pd.read_csv(path)
                    
                    # Verification: Row count before
                    before_count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
                    
                    # Create temporary table for UPSERT
                    temp_table = f"temp_{table}"
                    df.to_sql(temp_table, engine, if_exists='replace', index=False)
                    
                    # Build UPSERT query
                    cols = ", ".join(df.columns)
                    update_cols = ", ".join([f"{col} = EXCLUDED.{col}" for col in df.columns if col not in ['symbol', 'year_label', 'period_label']])
                    conflict_target = "symbol, year_label" if "year_label" in df.columns else "symbol, period_label"
                    
                    upsert_sql = f"""
                        INSERT INTO {table} ({cols})
                        SELECT {cols} FROM {temp_table}
                        ON CONFLICT ({conflict_target})
                        DO UPDATE SET {update_cols}
                    """
                    conn.execute(text(upsert_sql))
                    conn.execute(text(f"DROP TABLE {temp_table}"))
                    
                    # Verification: Row count after
                    after_count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
                    logging.info(f"Table '{table}': Rows before={before_count}, After={after_count}")

            # Data Quality Checks
            logging.info("Running Data Quality Checks...")
            null_checks = conn.execute(text("SELECT symbol FROM fact_profit_loss WHERE symbol IS NULL")).fetchall()
            if null_checks:
                logging.warning(f"Data Quality Alert: Found {len(null_checks)} rows with NULL symbols!")
            else:
                logging.info("Quality Check Passed: No NULL symbols found.")

    except Exception as e:
        logging.error(f"Error during loading: {e}")

if __name__ == "__main__":
    CLEAN_DIR = "data/clean"
    # Placeholder DB URL - typically from env vars
    DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/nifty100")
    
    load_to_postgres(CLEAN_DIR, DB_URL)
