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
        
        # Fetch latest ML score
        from analytics.models import MLScoreFact
        latest_score = MLScoreFact.objects.filter(company_id=symbol).order_by('-computed_at').first()
        
        # Simple response format for Chart.js
        return response.Response({
            'years': [pl.year_label for pl in pl_data],
            'sales': [float(pl.sales) if pl.sales else 0 for pl in pl_data],
            'net_profit': [float(pl.net_profit) if pl.net_profit else 0 for pl in pl_data],
            'operating_cf': [float(cf.operating_activity) if cf.operating_activity else 0 for cf in cf_data],
            'health_score': latest_score.overall_score if latest_score else 0,
            'health_label': latest_score.health_label if latest_score else 'N/A'
        })
