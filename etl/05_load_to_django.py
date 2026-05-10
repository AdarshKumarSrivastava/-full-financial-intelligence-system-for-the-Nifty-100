import os
import pandas as pd
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'b100_intelligence.settings')
django.setup()

from analytics.models import Company, FinancialYear, ProfitLossFact, BalanceSheetFact, CashFlowFact, AnalysisFact

def clean_data(data):
    """Convert NaN and inf values to None for Django."""
    import numpy as np
    return {k: (None if pd.isna(v) or v == np.inf or v == -np.inf else v) for k, v in data.items()}

from django.db import transaction

def load_companies(csv_path):
    df = pd.read_csv(csv_path)
    with transaction.atomic():
        for _, row in df.iterrows():
            defaults = clean_data({
                'company_name': row.get('company_name', ''),
                'sector': row.get('sector'),
                'sub_sector': row.get('sub_sector'),
                'company_logo': row.get('company_logo'),
                'website': row.get('website'),
                'nse_url': row.get('nse_profile'),
                'bse_url': row.get('bse_profile'),
                'face_value': row.get('face_value'),
                'book_value': row.get('book_value'),
                'about_company': row.get('about_company')
            })
            Company.objects.update_or_create(
                symbol=row['symbol'],
                defaults=defaults
            )
    print(f"Loaded {len(df)} companies.")

def load_financials(csv_path, model_class):
    df = pd.read_csv(csv_path)
    valid_fields = {f.name for f in model_class._meta.get_fields()}
    
    with transaction.atomic():
        for _, row in df.iterrows():
            try:
                company = Company.objects.get(symbol=row['symbol'])
                data = clean_data(row.to_dict())
                data = {k: v for k, v in data.items() if k in valid_fields}
                data['company'] = company
                if 'symbol' in data: del data['symbol']
                if 'id' in data: del data['id']
                
                unique_fields = {'company': company}
                if 'year_label' in data:
                    unique_fields['year_label'] = data['year_label']
                elif 'period_label' in data:
                    unique_fields['period_label'] = data['period_label']
                
                model_class.objects.update_or_create(
                    **unique_fields,
                    defaults=data
                )
            except Company.DoesNotExist:
                pass
            except Exception as e:
                print(f"Error loading row for {row.get('symbol')}: {e}")
    print(f"Loaded {len(df)} records into {model_class.__name__}.")

if __name__ == "__main__":
    CLEAN_DIR = "data/clean"
    
    load_companies(os.path.join(CLEAN_DIR, 'companies.csv'))
    load_financials(os.path.join(CLEAN_DIR, 'profitandloss.csv'), ProfitLossFact)
    load_financials(os.path.join(CLEAN_DIR, 'balancesheet.csv'), BalanceSheetFact)
    load_financials(os.path.join(CLEAN_DIR, 'cashflow.csv'), CashFlowFact)
    load_financials(os.path.join(CLEAN_DIR, 'analysis.csv'), AnalysisFact)
