from rest_framework import serializers
from analytics.models import Company, ProfitLossFact, BalanceSheetFact, CashFlowFact

class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = '__all__'

class ProfitLossSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfitLossFact
        fields = '__all__'
