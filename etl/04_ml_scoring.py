import os
import django
from datetime import datetime

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'b100_intelligence.settings')
django.setup()

from analytics.models import Company, ProfitLossFact, BalanceSheetFact, CashFlowFact, MLScoreFact

def calculate_ml_scores():
    companies = Company.objects.all()
    scores_created = 0

    for company in companies:
        try:
            # Filter for latest available records
            comp_pl = ProfitLossFact.objects.filter(company=company).order_by('-year_label')
            comp_bs = BalanceSheetFact.objects.filter(company=company).order_by('-year_label')
            comp_cf = CashFlowFact.objects.filter(company=company).order_by('-year_label')

            if not comp_pl.exists() or not comp_bs.exists():
                continue

            latest_pl = comp_pl[0]
            latest_bs = comp_bs[0]

            # 1. Profitability Score (0-20)
            prof_score = 0
            npm = float(latest_pl.net_profit_margin_pct or 0)
            opm = float(latest_pl.opm_pct or 0)
            
            if npm > 15: prof_score += 10
            elif npm > 10: prof_score += 5
            
            if opm > 20: prof_score += 10
            elif opm > 12: prof_score += 5

            # 2. Growth Score (0-20)
            growth_score = 0
            if comp_pl.count() > 1:
                prev_pl = comp_pl[1]
                if prev_pl.sales and prev_pl.sales > 0:
                    sales_growth = float((latest_pl.sales - prev_pl.sales) / prev_pl.sales) * 100
                    if sales_growth > 10: growth_score += 10
                if prev_pl.net_profit and prev_pl.net_profit > 0:
                    profit_growth = float((latest_pl.net_profit - prev_pl.net_profit) / prev_pl.net_profit) * 100
                    if profit_growth > 15: growth_score += 10

            # 3. Leverage Score (0-20)
            lev_score = 0
            d_e = float(latest_bs.debt_to_equity or 0)
            if d_e < 0.5: lev_score = 20
            elif d_e < 1.0: lev_score = 10

            # 4. Cashflow Score (0-20)
            cf_score = 0
            if comp_cf.exists():
                latest_cf = comp_cf[0]
                fcf = float(latest_cf.free_cash_flow or 0)
                if fcf > 0: cf_score += 10
                
                net_profit = float(latest_pl.net_profit or 0)
                if net_profit > 0:
                    operating_cf = float(latest_cf.operating_activity or 0)
                    conv = operating_cf / net_profit
                    if conv > 0.8: cf_score += 10

            # 5. Trend Score (0-20)
            trend_score = 0
            if comp_pl.count() >= 3:
                p1 = float(comp_pl[0].net_profit or 0)
                p2 = float(comp_pl[1].net_profit or 0)
                p3 = float(comp_pl[2].net_profit or 0)
                if p1 > p2 > p3: trend_score = 20
                elif p1 > p2: trend_score = 10

            overall_score = prof_score + growth_score + lev_score + cf_score + trend_score
            
            # Health Label
            if overall_score >= 80: label = 'EXCELLENT'
            elif overall_score >= 60: label = 'GOOD'
            elif overall_score >= 40: label = 'AVERAGE'
            elif overall_score >= 20: label = 'WEAK'
            else: label = 'POOR'

            MLScoreFact.objects.create(
                company=company,
                overall_score=overall_score,
                profitability_score=prof_score,
                growth_score=growth_score,
                leverage_score=lev_score,
                cashflow_score=cf_score,
                trend_score=trend_score,
                health_label=label
            )
            scores_created += 1

        except Exception as e:
            print(f"Error scoring {company.symbol}: {e}")

    print(f"Generated ML scores for {scores_created} companies.")

if __name__ == "__main__":
    calculate_ml_scores()
