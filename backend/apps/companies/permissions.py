from .models import CompanyMembership, CompanyRole


def user_company_ids(user):
    """Empresas donde el usuario tiene membresía activa. Base de todo el aislamiento multiempresa."""
    return CompanyMembership.objects.filter(user=user, status="active").values_list("company_id", flat=True)


def membership_for(user, company):
    return CompanyMembership.objects.filter(user=user, company=company, status="active").first()


def can_edit_company(user, company):
    m = membership_for(user, company)
    return bool(m and m.role in (CompanyRole.COMPANY_ADMIN, CompanyRole.COMMERCIAL, CompanyRole.TECHNICAL))
