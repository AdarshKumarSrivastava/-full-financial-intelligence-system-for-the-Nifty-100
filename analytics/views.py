from django.views.generic import TemplateView
from .models import Company

class DashboardView(TemplateView):
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['companies'] = Company.objects.all().order_by('company_name')
        return context
