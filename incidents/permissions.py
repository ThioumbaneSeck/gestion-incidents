from rest_framework import permissions


class EstResponsable(permissions.BasePermission):
    """Autorise uniquement les utilisateurs ayant le rôle 'responsable'."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "responsable"
        )


class EstTechnicien(permissions.BasePermission):
    """Autorise uniquement les utilisateurs ayant le rôle 'technicien'."""

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == "technicien"
        )


class IncidentPermission(permissions.BasePermission):
    """
    Contrôle l'accès en écriture à un incident précis (PATCH).
    La visibilité (qui VOIT quel incident) est gérée séparément
    dans le queryset du ViewSet. Les actions métier personnalisées
    (prendre-en-charge, resoudre, fermer) gèrent leurs propres règles
    via les méthodes du modèle Incident.
    """

    ACTIONS_METIER = {"prendre_en_charge", "resoudre", "fermer"}

    def has_object_permission(self, request, view, obj):
        # Lecture : autorisée si l'objet est déjà dans le queryset visible.
        if request.method in permissions.SAFE_METHODS:
            return True

        # Les actions métier appliquent déjà leurs propres règles
        # (voir Incident.prendre_en_charge / resoudre / fermer).
        if getattr(view, "action", None) in self.ACTIONS_METIER:
            return True

        # Un incident fermé ne peut plus être modifié (règle métier 4).
        if obj.statut == "ferme":
            return False

        user = request.user
        if user.role == "responsable":
            return True
        if user.role == "demandeur":
            return obj.demandeur_id == user.id
        if user.role == "technicien":
            return obj.technicien_id == user.id

        return False