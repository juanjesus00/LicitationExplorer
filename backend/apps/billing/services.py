from .models import PLANS, Subscription


def subscription_for(company):
    sub, _ = Subscription.objects.get_or_create(company=company)
    return sub


def within_limit(company, resource, current_count):
    """True si la empresa puede crear un elemento más de este recurso según su plan."""
    limits = subscription_for(company).limits()
    return current_count < limits[resource]


def plan_summary(company):
    sub = subscription_for(company)
    return {"plan": sub.plan, "name": sub.limits()["name"], "limits": {k: v for k, v in sub.limits().items() if k not in ("name",)}}


def available_plans():
    return [{"code": code, **data} for code, data in PLANS.items()]
