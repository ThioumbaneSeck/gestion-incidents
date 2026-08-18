from rest_framework import serializers

from .models import Categorie, Commentaire, Incident


class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = ["id", "nom", "description"]


class IncidentSerializer(serializers.ModelSerializer):
    demandeur = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Incident
        fields = [
            "id",
            "titre",
            "description",
            "priorite",
            "statut",
            "categorie",
            "demandeur",
            "technicien",
            "date_creation",
            "date_resolution",
            "solution",
        ]
        read_only_fields = ["statut", "technicien", "date_resolution", "solution"]


class CommentaireSerializer(serializers.ModelSerializer):
    auteur = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Commentaire
        fields = ["id", "incident", "auteur", "contenu", "date_creation"]