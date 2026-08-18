from rest_framework.routers import DefaultRouter

from .views import CategorieViewSet, CommentaireViewSet, IncidentViewSet

router = DefaultRouter()
router.register("incidents", IncidentViewSet, basename="incident")
router.register("categories", CategorieViewSet, basename="categorie")
router.register("commentaires", CommentaireViewSet, basename="commentaire")

app_name = "incidents"
urlpatterns = router.urls