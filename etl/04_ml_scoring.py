import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import os
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def calculate_ml_scores(db_url):
    """
    Computes financial health scores for all companies based on star-schema data.
    """
    engine = create_engine(db_url)
    
    # Load data
    pl_df = pd.read_sql("SELECT * FROM fact_profit_loss", engine)
    bs_df = pd.read_sql("SELECT * FROM fact_balance_sheet", engine)
    cf_df = pd.read_sql("SELECT * FROM fact_cash_flow", engine)
    
    symbols = pl_df['symbol'].unique()
    scores = []

    for symbol in symbols:
        try:
            # Filter for latest available year
            comp_pl = pl_df[pl_df['symbol'] == symbol].sort_values('year_label', ascending=False)
            comp_bs = bs_df[bs_df['symbol'] == symbol].sort_values('year_label', ascending=False)
            comp_cf = cf_df[cf_df['symbol'] == symbol].sort_values('year_label', ascending=False)

            if comp_pl.empty or comp_bs.empty:
                continue

            latest_pl = comp_pl.iloc[0]
            latest_bs = comp_bs.iloc[0]

            # 1. Profitability Score (0-20)
            # NPM > 15% (10 pts), OPM > 20% (10 pts)
            prof_score = 0
            if latest_pl['net_profit_margin_pct'] > 15: prof_score += 10
            elif latest_pl['net_profit_margin_pct'] > 10: prof_score += 5
            
            if latest_pl['opm_pct'] > 20: prof_score += 10
            elif latest_pl['opm_pct'] > 12: prof_score += 5

            # 2. Growth Score (0-20)
            # Sales Growth > 10% (10 pts), Profit Growth > 15% (10 pts)
            growth_score = 0
            # Assuming we compare with previous year if available
            if len(comp_pl) > 1:
                prev_pl = comp_pl.iloc[1]
                sales_growth = ((latest_pl['sales'] - prev_pl['sales']) / prev_pl['sales']) * 100
                profit_growth = ((latest_pl['net_profit'] - prev_pl['net_profit']) / prev_pl['net_profit']) * 100
                if sales_growth > 10: growth_score += 10
                if profit_growth > 15: growth_score += 10

            # 3. Leverage Score (0-20)
            # Debt/Equity < 0.5 (20 pts), < 1.0 (10 pts)
            lev_score = 0
            d_e = latest_bs['debt_to_equity']
            if d_e < 0.5: lev_score = 20
            elif d_e < 1.0: lev_score = 10

            # 4. Cashflow Score (0-20)
            # FCF positive (10 pts), Cash Conversion > 0.8 (10 pts)
            cf_score = 0
            if not comp_cf.empty:
                latest_cf = comp_cf.iloc[0]
                if latest_cf['free_cash_flow'] > 0: cf_score += 10
                # Cash Conversion = Operating Activity / Net Profit
                if latest_pl['net_profit'] > 0:
                    conv = latest_cf['operating_activity'] / latest_pl['net_profit']
                    if conv > 0.8: cf_score += 10

            # 5. Trend Score (0-20)
            # Consistent profit growth over 3 years
            trend_score = 0
            if len(comp_pl) >= 3:
                p1 = comp_pl.iloc[0]['net_profit']
                p2 = comp_pl.iloc[1]['net_profit']
                p3 = comp_pl.iloc[2]['net_profit']
                if p1 > p2 > p3: trend_score = 20
                elif p1 > p2: trend_score = 10

            overall_score = prof_score + growth_score + lev_score + cf_score + trend_score
            
            # Health Label
            if overall_score >= 80: label = 'EXCELLENT'
            elif overall_score >= 60: label = 'GOOD'
            elif overall_score >= 40: label = 'AVERAGE'
            elif overall_score >= 20: label = 'WEAK'
            else: label = 'POOR'

            scores.append({
                'symbol': symbol,
                'computed_at': datetime.now(),
                'overall_score': overall_score,
                'profitability_score': prof_score,
                'growth_score': growth_score,
                'leverage_score': lev_score,
                'cashflow_score': cf_score,
                'trend_score': trend_score,
                'health_label': label
            })

        except Exception as e:
            logging.error(f"Error scoring {symbol}: {e}")

    if scores:
        score_df = pd.DataFrame(scores)
        score_df.to_sql('fact_ml_scores', engine, if_exists='append', index=False)
        logging.info(f"Generated ML scores for {len(score_df)} companies.")

if __name__ == "__main__":
    DB_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/nifty100")
    calculate_ml_scores(DB_URL)
