from datetime import timedelta

from django.db.models import Q
from django.utils import timezone
from django_filters import rest_framework as filters

from .models import CompanyTenderState, Tender


class TenderFilter(filters.FilterSet):
    community = filters.NumberFilter(field_name="community_id")
    province = filters.NumberFilter(field_name="province_id")
    island = filters.NumberFilter(field_name="island_id")
    municipality = filters.NumberFilter(field_name="municipality_id")
    authority = filters.NumberFilter(field_name="authority_id")
    status = filters.CharFilter(method="filter_multi", field_name="status")
    contract_type = filters.CharFilter(method="filter_multi", field_name="contract_type")
    procedure = filters.CharFilter(field_name="procedure", lookup_expr="icontains")
    cpv = filters.CharFilter(method="filter_cpv")
    budget_min = filters.NumberFilter(field_name="budget_without_tax", lookup_expr="gte")
    budget_max = filters.NumberFilter(field_name="budget_without_tax", lookup_expr="lte")
    deadline = filters.CharFilter(method="filter_deadline")
    deadline_from = filters.DateFilter(field_name="submission_deadline", lookup_expr="date__gte")
    deadline_to = filters.DateFilter(field_name="submission_deadline", lookup_expr="date__lte")
    published_from = filters.DateFilter(field_name="published_at", lookup_expr="date__gte")
    published_to = filters.DateFilter(field_name="published_at", lookup_expr="date__lte")
    has_documents = filters.BooleanFilter(method="filter_has_documents")
    has_technical_criteria = filters.BooleanFilter(method="filter_technical_criteria")
    saved = filters.BooleanFilter(method="filter_saved")
    discarded = filters.BooleanFilter(method="filter_discarded")
    exclude_discarded = filters.BooleanFilter(method="filter_exclude_discarded")
    q = filters.CharFilter(method="filter_text")
    include_words = filters.CharFilter(method="filter_include")
    exclude_words = filters.CharFilter(method="filter_exclude")

    class Meta:
        model = Tender
        fields = []

    def _company(self):
        return getattr(self.request, "active_company", None)

    def filter_multi(self, qs, name, value):
        values = [v for v in value.split(",") if v]
        return qs.filter(**{f"{name}__in": values}) if values else qs

    def filter_cpv(self, qs, name, value):
        return qs.filter(Q(cpv_main__startswith=value) | Q(cpv_secondary__contains=[value]))

    def filter_deadline(self, qs, name, value):
        now = timezone.now()
        days = {"hoy": 0, "3": 3, "7": 7, "15": 15, "30": 30}
        if value not in days:
            return qs
        end = now + timedelta(days=days[value]) if days[value] else now.replace(hour=23, minute=59)
        return qs.filter(submission_deadline__gte=now, submission_deadline__lte=end)

    def filter_has_documents(self, qs, name, value):
        return qs.filter(documents__isnull=False).distinct() if value else qs

    def filter_technical_criteria(self, qs, name, value):
        if value:
            return qs.filter(criteria__kind="subjective").distinct()
        return qs

    def _state_qs(self):
        return CompanyTenderState.objects.filter(company=self._company())

    def filter_saved(self, qs, name, value):
        if self._company() is None:
            return qs.none() if value else qs
        ids = self._state_qs().filter(saved=True).values("tender_id")
        return qs.filter(id__in=ids) if value else qs

    def filter_discarded(self, qs, name, value):
        if self._company() is None:
            return qs.none() if value else qs
        ids = self._state_qs().filter(discarded=True).values("tender_id")
        return qs.filter(id__in=ids) if value else qs

    def filter_exclude_discarded(self, qs, name, value):
        if not value or self._company() is None:
            return qs
        ids = self._state_qs().filter(discarded=True).values("tender_id")
        return qs.exclude(id__in=ids)

    def filter_text(self, qs, name, value):
        terms = [t for t in value.split() if t]
        for term in terms:
            qs = qs.filter(
                Q(title__icontains=term) | Q(description__icontains=term)
                | Q(authority__name__icontains=term) | Q(file_number__icontains=term)
            )
        return qs

    def filter_include(self, qs, name, value):
        for word in [w for w in value.split(",") if w.strip()]:
            qs = qs.filter(Q(title__icontains=word.strip()) | Q(description__icontains=word.strip()))
        return qs

    def filter_exclude(self, qs, name, value):
        for word in [w for w in value.split(",") if w.strip()]:
            qs = qs.exclude(Q(title__icontains=word.strip()) | Q(description__icontains=word.strip()))
        return qs
