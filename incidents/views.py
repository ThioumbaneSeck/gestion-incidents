from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Q

from .models import Categorie, Commentaire, Incident
from .permissions import IncidentPermission
from .serializers import CategorieSerializer, CommentaireSerializer, IncidentSerializer


class CategorieViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Categorie.objects.all()
    serializer_class = CategorieSerializer
    permission_classes = [IsAuthenticated]


class IncidentViewSet(viewsets.ModelViewSet):
    serializer_class = IncidentSerializer
    permission_classes = [IsAuthenticated, IncidentPermission]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        if user.role == "responsable":
            return Incident.objects.all()
        if user.role == "technicien":
            return Incident.objects.filter(
                Q(technicien=user) | Q(technicien__isnull=True)
            )
        # demandeur
        return Incident.objects.filter(demandeur=user)

    def perform_create(self, serializer):
        serializer.save(demandeur=self.request.user)

    def perform_update(self, serializer):
        from rest_framework.exceptions import PermissionDenied
        if serializer.instance.statut == "ferme":
            raise PermissionDenied("Un incident fermé ne peut plus être modifié.")
        serializer.save()

    @action(detail=True, methods=["post"], url_path="prendre-en-charge")
    def prendre_en_charge(self, request, pk=None):
        incident = self.get_object()
        try:
            incident.prendre_en_charge(request.user)
        except Incident.ErreurMetier as e:
            return Response({"detail": e.message}, status=self._code_http(e.code))
        return Response(IncidentSerializer(incident).data)

    @action(detail=True, methods=["post"])
    def resoudre(self, request, pk=None):
        incident = self.get_object()
        solution = request.data.get("solution", "")
        try:
            incident.resoudre(request.user, solution)
        except Incident.ErreurMetier as e:
            return Response({"detail": e.message}, status=self._code_http(e.code))
        return Response(IncidentSerializer(incident).data)

    @action(detail=True, methods=["post"])
    def fermer(self, request, pk=None):
        incident = self.get_object()
        try:
            incident.fermer(request.user)
        except Incident.ErreurMetier as e:
            return Response({"detail": e.message}, status=self._code_http(e.code))
        return Response(IncidentSerializer(incident).data)

    @staticmethod
    def _code_http(code):
        return {
            "permission": status.HTTP_403_FORBIDDEN,
            "conflit": status.HTTP_409_CONFLICT,
            "invalide": status.HTTP_400_BAD_REQUEST,
        }.get(code, status.HTTP_400_BAD_REQUEST)


class CommentaireViewSet(viewsets.ModelViewSet):
    serializer_class = CommentaireSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        # Un commentaire est visible si l'incident lié l'est aussi.
        user = self.request.user
        if user.role == "responsable":
            return Commentaire.objects.all()
        if user.role == "technicien":
            return Commentaire.objects.filter(
                Q(incident__technicien=user) | Q(incident__technicien__isnull=True)
            )
        return Commentaire.objects.filter(incident__demandeur=user)

    def perform_create(self, serializer):
        serializer.save(auteur=self.request.user)