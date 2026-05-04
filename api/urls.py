from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CompanyViewSet, FinancialDataView

router = DefaultRouter()
router.register(r'companies', CompanyViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('companies/<str:symbol>/analytics/', FinancialDataView.as_view(), name='company-analytics'),
]
