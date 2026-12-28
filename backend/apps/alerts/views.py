from rest_framework import generics, mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import audit
from apps.companies.models import Company
from apps.companies.permissions import can_edit_company, user_company_ids
from apps.matching.serializers import TenderMatchSerializer

from .models import Alert, AlertDelivery, Notification
from .serializers import AlertDeliverySerializer, AlertSerializer, NotificationSerializer
from .services import preview


def _company(request, company_pk):
    if company_pk not in set(user_company_ids(request.user)):
        raise NotFound("Empresa no encontrada.")
    return Company.objects.get(pk=company_pk)


class AlertViewSet(viewsets.ModelViewSet):
    """CRUD de alertas. Solo se ven alertas de empresas del usuario."""

    permission_classes = [IsAuthenticated]
    serializer_class = AlertSerializer

    def _company_from_query(self):
        raw = self.request.query_params.get("company")
        if not raw or not raw.isdigit():
            raise NotFound("Indique la empresa con ?company=<id>.")
        return _company(self.request, int(raw))

    def get_queryset(self):
        company_ids = list(user_company_ids(self.request.user))
        return Alert.objects.filter(company_id__in=company_ids)

    def perform_create(self, serializer):
        company = self._company_from_query()
        if not can_edit_company(self.request.user, company):
            raise PermissionDenied("Sin permiso para crear alertas.")
        alert = serializer.save(company=company, created_by=self.request.user)
        audit(self.request.user, "alert.created", company=company, target=alert.id)

    def perform_update(self, serializer):
        alert = serializer.instance
        if not can_edit_company(self.request.user, alert.company):
            raise PermissionDenied("Sin permiso para editar alertas.")
        serializer.save()

    def perform_destroy(self, instance):
        if not can_edit_company(self.request.user, instance.company):
            raise PermissionDenied("Sin permiso para eliminar alertas.")
        audit(self.request.user, "alert.deleted", company=instance.company, target=instance.id)
        instance.delete()

    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        alert = self.get_object()
        self._require_edit(alert)
        alert.is_active = False
        alert.save(update_fields=["is_active", "updated_at"])
        return Response(AlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def resume(self, request, pk=None):
        alert = self.get_object()
        self._require_edit(alert)
        alert.is_active = True
        alert.save(update_fields=["is_active", "updated_at"])
        return Response(AlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        alert = self.get_object()
        self._require_edit(alert)
        alert.pk = None
        alert.name = f"{alert.name} (copia)"
        alert.is_active = False
        alert.save()
        return Response(AlertSerializer(alert).data, status=201)

    @action(detail=True, methods=["post"])
    def preview(self, request, pk=None):
        alert = self.get_object()
        matches = preview(alert)
        return Response({"count": len(matches),
                         "results": TenderMatchSerializer(matches, many=True).data})

    @action(detail=True, methods=["get"], url_path="deliveries")
    def deliveries(self, request, pk=None):
        alert = self.get_object()
        return Response(AlertDeliverySerializer(alert.deliveries.all()[:50], many=True).data)

    def _require_edit(self, alert):
        if not can_edit_company(self.request.user, alert.company):
            raise PermissionDenied("Sin permiso para cambiar esta alerta.")


class NotificationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)


class NotificationReadView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        notif = Notification.objects.filter(pk=pk, user=request.user).first()
        if notif is None:
            raise NotFound("Notificación no encontrada.")
        from django.utils import timezone
        notif.read_at = timezone.now()
        notif.save(update_fields=["read_at"])
        return Response(NotificationSerializer(notif).data)
