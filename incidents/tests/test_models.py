from django.contrib.auth import get_user_model
from django.test import TestCase

from incidents.models import Categorie, Incident

Utilisateur = get_user_model()


class IncidentTransitionsTest(TestCase):
    """Tests unitaires sur la logique métier du modèle Incident."""

    def setUp(self):
        self.demandeur = Utilisateur.objects.create_user(
            username="demandeur1", password="pass1234", role="demandeur"
        )
        self.technicien = Utilisateur.objects.create_user(
            username="tech1", password="pass1234", role="technicien"
        )
        self.autre_technicien = Utilisateur.objects.create_user(
            username="tech2", password="pass1234", role="technicien"
        )
        self.responsable = Utilisateur.objects.create_user(
            username="respo1", password="pass1234", role="responsable"
        )
        self.categorie = Categorie.objects.create(nom="Réseau")
        self.incident = Incident.objects.create(
            titre="Panne réseau",
            description="Plus de connexion",
            demandeur=self.demandeur,
            categorie=self.categorie,
        )

    # --- prendre_en_charge ---

    def test_prendre_en_charge_donnee_valide(self):
        """Un technicien prend en charge un incident non affecté : succès."""
        self.incident.prendre_en_charge(self.technicien)
        self.assertEqual(self.incident.statut, "en_cours")
        self.assertEqual(self.incident.technicien, self.technicien)

    def test_prendre_en_charge_refuse_si_non_technicien(self):
        """Règle métier : seul un technicien peut prendre en charge (valeur invalide)."""
        with self.assertRaises(Incident.ErreurMetier):
            self.incident.prendre_en_charge(self.demandeur)

    def test_prendre_en_charge_refuse_si_deja_affecte(self):
        """Règle métier 7 : un incident affecté ne peut pas être repris par un second technicien."""
        self.incident.prendre_en_charge(self.technicien)
        with self.assertRaises(Incident.ErreurMetier):
            self.incident.prendre_en_charge(self.autre_technicien)

    # --- resoudre ---

    def test_resoudre_exige_solution_non_vide(self):
        """Règle métier 5 : la résolution exige une solution non vide (donnée obligatoire absente)."""
        self.incident.prendre_en_charge(self.technicien)
        with self.assertRaises(Incident.ErreurMetier):
            self.incident.resoudre(self.technicien, "")

    def test_resoudre_donnee_valide(self):
        """Résolution valide par le technicien affecté."""
        self.incident.prendre_en_charge(self.technicien)
        self.incident.resoudre(self.technicien, "Câble remplacé")
        self.assertEqual(self.incident.statut, "resolu")
        self.assertEqual(self.incident.solution, "Câble remplacé")
        self.assertIsNotNone(self.incident.date_resolution)

    # --- fermer ---

    def test_fermer_refuse_si_pas_resolu(self):
        """Transition d'état interdite : on ne peut pas fermer un incident non résolu."""
        with self.assertRaises(Incident.ErreurMetier):
            self.incident.fermer(self.demandeur)

    def test_fermer_par_demandeur_donnee_valide(self):
        """Le demandeur peut fermer son incident une fois résolu."""
        self.incident.prendre_en_charge(self.technicien)
        self.incident.resoudre(self.technicien, "Câble remplacé")
        self.incident.fermer(self.demandeur)
        self.assertEqual(self.incident.statut, "ferme")

    def test_fermer_refuse_si_ni_demandeur_ni_responsable(self):
        """Règle métier 6 : seul le demandeur concerné ou un responsable peut fermer."""
        self.incident.prendre_en_charge(self.technicien)
        self.incident.resoudre(self.technicien, "Câble remplacé")
        with self.assertRaises(Incident.ErreurMetier):
            self.incident.fermer(self.technicien)