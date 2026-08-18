from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from incidents.models import Categorie, Incident

Utilisateur = get_user_model()


class IncidentApiTest(APITestCase):
    """Tests d'intégration sur l'API des incidents."""

    def setUp(self):
        self.demandeur = Utilisateur.objects.create_user(
            username="demandeur1", password="pass1234", role="demandeur"
        )
        self.autre_demandeur = Utilisateur.objects.create_user(
            username="demandeur2", password="pass1234", role="demandeur"
        )
        self.technicien = Utilisateur.objects.create_user(
            username="tech1", password="pass1234", role="technicien"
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

    # --- Accès sans authentification ---

    def test_acces_sans_authentification_refuse(self):
        url = "/api/v1/incidents/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    # --- Propriété des données / visibilité ---

    def test_demandeur_ne_consulte_pas_incident_autrui(self):
        """Un demandeur ne voit pas les incidents des autres : 404 (pas 403)."""
        self.client.force_authenticate(self.autre_demandeur)
        url = f"/api/v1/incidents/{self.incident.id}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_demandeur_consulte_son_propre_incident(self):
        """Accès autorisé : le demandeur voit son propre incident."""
        self.client.force_authenticate(self.demandeur)
        url = f"/api/v1/incidents/{self.incident.id}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_responsable_voit_tous_les_incidents(self):
        self.client.force_authenticate(self.responsable)
        response = self.client.get("/api/v1/incidents/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    # --- Ressource inexistante ---

    def test_incident_inexistant_retourne_404(self):
        self.client.force_authenticate(self.responsable)
        response = self.client.get("/api/v1/incidents/9999/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- Création valide / invalide ---

    def test_creation_incident_valide(self):
        self.client.force_authenticate(self.demandeur)
        data = {
            "titre": "Imprimante en panne",
            "description": "Ne s'allume plus",
            "priorite": "haute",
            "categorie": self.categorie.id,
        }
        response = self.client.post("/api/v1/incidents/", data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["demandeur"], self.demandeur.id)
        self.assertEqual(response.data["statut"], "ouvert")

    def test_creation_incident_invalide_titre_absent(self):
        """Donnée obligatoire absente : le titre est requis."""
        self.client.force_authenticate(self.demandeur)
        data = {
            "description": "Ne s'allume plus",
            "priorite": "haute",
        }
        response = self.client.post("/api/v1/incidents/", data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    # --- Interdiction par rôle ---

    def test_demandeur_ne_peut_pas_prendre_en_charge(self):
        """Accès interdit par rôle : un demandeur n'est pas un technicien."""
        self.client.force_authenticate(self.demandeur)
        url = f"/api/v1/incidents/{self.incident.id}/prendre-en-charge/"
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # --- Actions métier (2 minimum requis) ---

    def test_action_prendre_en_charge(self):
        self.client.force_authenticate(self.technicien)
        url = f"/api/v1/incidents/{self.incident.id}/prendre-en-charge/"
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Vérifie l'état réellement enregistré en base
        self.incident.refresh_from_db()
        self.assertEqual(self.incident.statut, "en_cours")
        self.assertEqual(self.incident.technicien, self.technicien)

    def test_action_resoudre(self):
        self.incident.prendre_en_charge(self.technicien)
        self.client.force_authenticate(self.technicien)
        url = f"/api/v1/incidents/{self.incident.id}/resoudre/"
        response = self.client.post(url, {"solution": "Câble remplacé"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.incident.refresh_from_db()
        self.assertEqual(self.incident.statut, "resolu")
        self.assertEqual(self.incident.solution, "Câble remplacé")

    def test_action_fermer(self):
        """Troisième action métier : fermeture par le demandeur."""
        self.incident.prendre_en_charge(self.technicien)
        self.incident.resoudre(self.technicien, "Câble remplacé")
        self.client.force_authenticate(self.demandeur)
        url = f"/api/v1/incidents/{self.incident.id}/fermer/"
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.incident.refresh_from_db()
        self.assertEqual(self.incident.statut, "ferme")

    def test_fermer_refuse_pour_utilisateur_non_concerne(self):
        """Permission : le technicien affecté voit l'incident mais ne peut pas le fermer."""
        self.incident.prendre_en_charge(self.technicien)
        self.incident.resoudre(self.technicien, "Câble remplacé")
        self.client.force_authenticate(self.technicien)
        url = f"/api/v1/incidents/{self.incident.id}/fermer/"
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_incident_ferme_ne_peut_plus_etre_modifie(self):
        """Règle métier 4 : un incident fermé est verrouillé en écriture (PATCH)."""
        self.incident.prendre_en_charge(self.technicien)
        self.incident.resoudre(self.technicien, "Câble remplacé")
        self.incident.fermer(self.demandeur)

        self.client.force_authenticate(self.demandeur)
        url = f"/api/v1/incidents/{self.incident.id}/"
        response = self.client.patch(url, {"titre": "Nouveau titre"})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_technicien_voit_incidents_non_affectes(self):
        """Visibilité : un technicien voit les incidents non affectés."""
        self.client.force_authenticate(self.technicien)
        url = f"/api/v1/incidents/{self.incident.id}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_technicien_ne_voit_pas_incident_affecte_a_un_autre(self):
        """Visibilité : un technicien ne voit pas l'incident affecté à un collègue."""
        autre_technicien = Utilisateur.objects.create_user(
            username="tech2", password="pass1234", role="technicien"
        )
        self.incident.prendre_en_charge(self.technicien)
        self.client.force_authenticate(autre_technicien)
        url = f"/api/v1/incidents/{self.incident.id}/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)