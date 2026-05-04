from rest_framework import viewsets, views, response
from analytics.models import Company, ProfitLossFact, BalanceSheetFact, CashFlowFact
from .serializers import CompanySerializer
import pandas as pd

class CompanyViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer

class FinancialDataView(views.APIView):
    def get(self, request, symbol):
        # Fetch historical data for charts
        pl_data = ProfitLossFact.objects.filter(company_id=symbol).order_by('year_label')
        cf_data = CashFlowFact.objects.filter(company_id=symbol).order_by('year_label')
        
        # Simple response format for Chart.js
        return response.Response({
            'years': [pl.year_label for pl in pl_data],
            'sales': [float(pl.sales) if pl.sales else 0 for pl in pl_data],
            'net_profit': [float(pl.net_profit) if pl.net_profit else 0 for pl in pl_data],
            'operating_cf': [float(cf.operating_activity) if cf.operating_activity else 0 for cf in cf_data],
            # Placeholder for ML health data
            'health_score': 75,
            'health_label': 'GOOD'
        })
