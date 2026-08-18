from django.conf import settings
from django.db import models


class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.nom


class Incident(models.Model):
    class Priorite(models.TextChoices):
        BASSE = "basse", "Basse"
        NORMALE = "normale", "Normale"
        HAUTE = "haute", "Haute"
        CRITIQUE = "critique", "Critique"

    class Statut(models.TextChoices):
        OUVERT = "ouvert", "Ouvert"
        EN_COURS = "en_cours", "En cours"
        RESOLU = "resolu", "Résolu"
        FERME = "ferme", "Fermé"

    titre = models.CharField(max_length=200)
    description = models.TextField()
    priorite = models.CharField(
        max_length=20, choices=Priorite.choices, default=Priorite.NORMALE
    )
    statut = models.CharField(
        max_length=20, choices=Statut.choices, default=Statut.OUVERT
    )

    categorie = models.ForeignKey(
        Categorie, on_delete=models.PROTECT, related_name="incidents",
        null=True, blank=True,
    )
    demandeur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="incidents_demandes",
    )
    technicien = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        related_name="incidents_assignes", null=True, blank=True,
    )

    date_creation = models.DateTimeField(auto_now_add=True)
    date_resolution = models.DateTimeField(null=True, blank=True)
    solution = models.TextField(blank=True)

    class ErreurMetier(Exception):
        """Erreur levée quand une transition métier est invalide."""
        def __init__(self, message, code="invalide"):
            self.message = message
            self.code = code
            super().__init__(message)

    def prendre_en_charge(self, technicien):
        if technicien.role != "technicien":
            raise Incident.ErreurMetier("Seul un technicien peut prendre en charge un incident.", "permission")
        if self.technicien_id is not None:
            raise Incident.ErreurMetier("Cet incident est déjà affecté à un technicien.", "conflit")
        if self.statut == "ferme":
            raise Incident.ErreurMetier("Un incident fermé ne peut plus être modifié.", "conflit")

        self.technicien = technicien
        self.statut = "en_cours"
        self.save()

    def resoudre(self, technicien, solution):
        if self.technicien_id != technicien.id:
            raise Incident.ErreurMetier("Seul le technicien affecté peut résoudre cet incident.", "permission")
        if not solution or not solution.strip():
            raise Incident.ErreurMetier("La résolution exige une solution non vide.", "invalide")
        if self.statut == "ferme":
            raise Incident.ErreurMetier("Un incident fermé ne peut plus être modifié.", "conflit")

        from django.utils import timezone
        self.solution = solution
        self.statut = "resolu"
        self.date_resolution = timezone.now()
        self.save()

    def fermer(self, utilisateur):
        if self.statut != "resolu":
            raise Incident.ErreurMetier("Seul un incident résolu peut être fermé.", "conflit")
        est_demandeur = self.demandeur_id == utilisateur.id
        est_responsable = utilisateur.role == "responsable"
        if not (est_demandeur or est_responsable):
            raise Incident.ErreurMetier("Seul le demandeur ou un responsable peut fermer cet incident.", "permission")

        self.statut = "ferme"
        self.save()
        
    def __str__(self):
        return f"#{self.pk} - {self.titre} ({self.statut})"


class Commentaire(models.Model):
    incident = models.ForeignKey(
        Incident, on_delete=models.CASCADE, related_name="commentaires"
    )
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    contenu = models.TextField()
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commentaire de {self.auteur} sur #{self.incident_id}"