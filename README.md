# API Gestion des incidents informatiques

API REST développée avec Django et Django REST Framework dans le cadre du
Master 1 IAGE — Sujet 1.

## Fonctionnalités

- Gestion des incidents informatiques avec workflow : ouvert → en_cours → résolu → fermé
- 3 rôles : demandeur, technicien, responsable
- Authentification par JWT
- Permissions basées sur les rôles et la propriété des données
- Documentation OpenAPI (Swagger)

## Installation en local

### 1. Cloner le projet et créer l'environnement virtuel

```bash
python3 -m venv venv
source venv/bin/activate   # Windows : venv\Scripts\activate
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Configurer les variables d'environnement

```bash
cp .env.example .env
```

Puis éditer `.env` et renseigner `SECRET_KEY` et `POSTGRES_PASSWORD`.

### 4. Appliquer les migrations

```bash
python manage.py migrate
```

### 5. Créer un super-utilisateur (optionnel, pour l'admin)

```bash
python manage.py createsuperuser
```

### 6. Lancer le serveur

```bash
python manage.py runserver
```

L'API est accessible sur `http://127.0.0.1:8000/`.

## Documentation de l'API

Une fois le serveur lancé, la documentation Swagger est disponible sur :