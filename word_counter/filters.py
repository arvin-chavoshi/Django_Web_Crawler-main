import django_filters
from .models import Mail

class MailFilter(django_filters.FilterSet):

    created_after = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_before = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = Mail
        fields = ['created_after','created_before']