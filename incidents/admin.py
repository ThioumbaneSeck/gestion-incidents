from django.contrib import admin

from .models import Categorie, Commentaire, Incident


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ("nom",)


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("id", "titre", "statut", "priorite", "demandeur", "technicien")
    list_filter = ("statut", "priorite")


@admin.register(Commentaire)
class CommentaireAdmin(admin.ModelAdmin):
    list_display = ("id", "incident", "auteur", "date_creation")