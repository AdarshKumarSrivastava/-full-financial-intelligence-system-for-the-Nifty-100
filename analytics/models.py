from django.db import models

class Company(models.Model):
    symbol = models.CharField(max_length=20, primary_key=True)
    company_name = models.CharField(max_length=255)
    sector = models.CharField(max_length=100, null=True, blank=True)
    sub_sector = models.CharField(max_length=100, null=True, blank=True)
    company_logo = models.TextField(null=True, blank=True)
    website = models.URLField(null=True, blank=True)
    nse_url = models.URLField(null=True, blank=True)
    bse_url = models.URLField(null=True, blank=True)
    face_value = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    book_value = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    about_company = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'dim_company'

class FinancialYear(models.Model):
    year_label = models.CharField(max_length=20, unique=True)
    fiscal_year = models.IntegerField(null=True)
    quarter = models.CharField(max_length=2, null=True, blank=True)
    is_ttm = models.BooleanField(default=False)
    is_half_year = models.BooleanField(default=False)
    sort_order = models.IntegerField(null=True)

    class Meta:
        db_table = 'dim_year'

class ProfitLossFact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, to_field='symbol')
    year_label = models.CharField(max_length=20)
    sales = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    expenses = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    operating_profit = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    opm_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    other_income = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    interest = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    depreciation = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    profit_before_tax = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    tax_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    net_profit = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    eps = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    dividend_payout_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    
    # Computed columns
    net_profit_margin_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    expense_ratio_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    interest_coverage = models.DecimalField(max_digits=10, decimal_places=2, null=True)

    class Meta:
        db_table = 'fact_profit_loss'
        unique_together = ('company', 'year_label')

class BalanceSheetFact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, to_field='symbol')
    year_label = models.CharField(max_length=20)
    equity_capital = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    reserves = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    borrowings = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    other_liabilities = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    total_liabilities = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    fixed_assets = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    cwip = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    investments = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    other_assets = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    total_assets = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    
    # Computed
    debt_to_equity = models.DecimalField(max_digits=10, decimal_places=4, null=True)
    equity_ratio = models.DecimalField(max_digits=10, decimal_places=4, null=True)

    class Meta:
        db_table = 'fact_balance_sheet'
        unique_together = ('company', 'year_label')

class CashFlowFact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, to_field='symbol')
    year_label = models.CharField(max_length=20)
    operating_activity = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    investing_activity = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    financing_activity = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    net_cash_flow = models.DecimalField(max_digits=15, decimal_places=2, null=True)
    free_cash_flow = models.DecimalField(max_digits=15, decimal_places=2, null=True)

    class Meta:
        db_table = 'fact_cash_flow'
        unique_together = ('company', 'year_label')

class AnalysisFact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, to_field='symbol')
    period_label = models.CharField(max_length=10)
    compounded_sales_growth_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    compounded_profit_growth_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    stock_price_cagr_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)
    roe_pct = models.DecimalField(max_digits=10, decimal_places=2, null=True)

    class Meta:
        db_table = 'fact_analysis'
        unique_together = ('company', 'period_label')
class MLScoreFact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, to_field='symbol')
    computed_at = models.DateTimeField(auto_now_add=True)
    overall_score = models.IntegerField()
    profitability_score = models.IntegerField()
    growth_score = models.IntegerField()
    leverage_score = models.IntegerField()
    cashflow_score = models.IntegerField()
    trend_score = models.IntegerField()
    health_label = models.CharField(max_length=50)

    class Meta:
        db_table = 'fact_ml_scores'

class ProsConsFact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, to_field='symbol')
    is_pro = models.BooleanField()
    text = models.TextField()

    class Meta:
        db_table = 'fact_pros_cons'
