import pandas as pd
import numpy as np
import os
import re
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def standardize_year(year_str):
    """
    Standardizes year strings like 'Mar-24', 'Mar 2024', 'TTM' to a consistent format.
    Returns (year_label, fiscal_year, sort_order, is_ttm)
    """
    if pd.isna(year_str) or str(year_str).lower() in ['nan', 'null', '']:
        return None, None, None, False
    
    year_str = str(year_str).strip()
    
    if year_str.upper() == 'TTM':
        return 'TTM', 9999, 9999, True
    
    # Handle 'Mar-24' or 'Mar 2024'
    match = re.search(r"([a-zA-Z]+)[-\s](\d+)", year_str)
    if match:
        month = match.group(1)
        year = match.group(2)
        
        # Handle 2-digit year
        if len(year) == 2:
            year = "20" + year
        
        year_int = int(year)
        # Month mapping for sorting or fiscal year adjustment if needed
        # Standardize label to 'Month YYYY'
        label = f"{month.capitalize()} {year}"
        return label, year_int, year_int, False

    return year_str, None, None, False

def parse_analysis_metric(val):
    """
    Parses strings like '10 Years: 11%' into ('10Y', 11.0)
    """
    if pd.isna(val) or str(val).lower() in ['nan', 'null', '']:
        return None, None
    
    val = str(val).strip()
    match = re.search(r"(\d+)\s*Years?:\s*(-?\d+\.?\d*)%", val)
    if match:
        period = match.group(1) + "Y"
        value = float(match.group(2))
        return period, value
    
    if "TTM" in val:
        match = re.search(r"TTM:\s*(-?\d+\.?\d*)%", val)
        if match:
            return "TTM", float(match.group(1))
            
    return None, None

def transform_data(raw_dir, clean_dir, sector_mapping_path):
    """
    Cleans and transforms raw CSVs into standardized formats.
    """
    if not os.path.exists(clean_dir):
        os.makedirs(clean_dir)
        
    sector_mapping = pd.read_csv(sector_mapping_path)
    
    # List of tables to process
    tables = ['companies', 'balancesheet', 'profitandloss', 'cashflow', 'analysis', 'prosandcons']
    
    dfs = {}
    for table in tables:
        path = os.path.join(raw_dir, f"{table}.csv")
        if os.path.exists(path):
            dfs[table] = pd.read_csv(path)
            logging.info(f"Loaded raw table: {table}")
        else:
            logging.warning(f"Raw table not found: {path}")

    # 1. Clean companies
    if 'companies' in dfs:
        df = dfs['companies']
        df['company_name'] = df['company_name'].str.strip().str.replace(r"[\r\n]+", " ", regex=True)
        # Merge with sector mapping
        df = df.merge(sector_mapping, on='symbol', how='left')
        dfs['companies'] = df

    # 2. Clean Year in financial tables
    for table in ['balancesheet', 'profitandloss', 'cashflow']:
        if table in dfs:
            df = dfs[table]
            if 'year' in df.columns:
                # Apply standardization
                standardized = df['year'].apply(standardize_year)
                df['year_label'] = standardized.apply(lambda x: x[0])
                df['fiscal_year'] = standardized.apply(lambda x: x[1])
                df['sort_order'] = standardized.apply(lambda x: x[2])
                df['is_ttm'] = standardized.apply(lambda x: x[3])
                
    # 3. Compute Metrics
    if 'balancesheet' in dfs:
        df = dfs['balancesheet']
        # borrowings / (equity_capital + reserves)
        df['debt_to_equity'] = df['borrowings'] / (df['equity_capital'] + df['reserves'])
        # (equity_capital + reserves) / total_assets
        df['equity_ratio'] = (df['equity_capital'] + df['reserves']) / df['total_assets']
        
    if 'profitandloss' in dfs:
        df = dfs['profitandloss']
        # (net_profit / sales) * 100
        df['net_profit_margin_pct'] = (df['net_profit'] / df['sales']) * 100
        # (expenses / sales) * 100
        df['expense_ratio_pct'] = (df['expenses'] / df['sales']) * 100
        # operating_profit / interest
        df['interest_coverage'] = df['operating_profit'] / df['interest']

    if 'cashflow' in dfs:
        df = dfs['cashflow']
        # free_cash_flow = operating_activity + investing_activity
        df['free_cash_flow'] = df['operating_activity'] + df['investing_activity']

    # 4. Analysis table specific parsing
    if 'analysis' in dfs:
        df = dfs['analysis']
        # Columns: 'compounded_sales_growth', 'compounded_profit_growth', 'stock_price_cagr', 'roe'
        # We want to normalize this. However, for the star schema fact_analysis, 
        # it expects one row per symbol/period.
        # But our current CSV has periods inside the strings.
        # This is tricky because one row in CSV has multiple periods in strings? 
        # No, wait. Let's look at the data again.
        
        # Actually, let's just parse the values and keep the structure if it matches fact_analysis.
        # fact_analysis columns: symbol, period_label, compounded_sales_growth_pct, compounded_profit_growth_pct, stock_price_cagr_pct, roe_pct
        
        normalized_rows = []
        for _, row in df.iterrows():
            symbol = row['symbol']
            # We assume all metrics in one row belong to the same period if we can find it.
            # But they might be different. Let's try to find a period from any of them.
            period = None
            for col in ['compounded_sales_growth', 'compounded_profit_growth', 'stock_price_cagr', 'roe']:
                p, v = parse_analysis_metric(row[col])
                if p:
                    period = p
                    break
            
            if period:
                metrics = {}
                for col in ['compounded_sales_growth', 'compounded_profit_growth', 'stock_price_cagr', 'roe']:
                    _, v = parse_analysis_metric(row[col])
                    metrics[f"{col}_pct"] = v
                
                metrics['symbol'] = symbol
                metrics['period_label'] = period
                normalized_rows.append(metrics)
        
        dfs['analysis'] = pd.DataFrame(normalized_rows)

    # 5. Pros and Cons transformation
    if 'prosandcons' in dfs:
        df = dfs['prosandcons']
        # Convert wide (pros, cons) to long (is_pro, text)
        pros = df[['symbol', 'pros']].dropna().rename(columns={'pros': 'text'})
        pros['is_pro'] = True
        
        cons = df[['symbol', 'cons']].dropna().rename(columns={'cons': 'text'})
        cons['is_pro'] = False
        
        dfs['prosandcons'] = pd.concat([pros, cons], ignore_index=True)

    # Save cleaned tables
    for table, df in dfs.items():
        output_path = os.path.join(clean_dir, f"{table}.csv")
        df.to_csv(output_path, index=False)
        logging.info(f"Saved cleaned table: {table} to {output_path}")

if __name__ == "__main__":
    RAW_DIR = "data/raw"
    CLEAN_DIR = "data/clean"
    SECTOR_MAPPING = "data/sector_mapping.csv"
    
    transform_data(RAW_DIR, CLEAN_DIR, SECTOR_MAPPING)
