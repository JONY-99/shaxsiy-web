from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api

router = DefaultRouter()
router.register("projects", api.ProjectViewSet, basename="api-projects")
router.register("articles", api.ArticleViewSet, basename="api-articles")
router.register("services", api.ServiceViewSet, basename="api-services")
router.register("certificates", api.CertificateViewSet, basename="api-certs")
router.register("pages", api.PageViewSet, basename="api-pages")

urlpatterns = [
    path("orders/", api.OrderCreate.as_view()),
    path("track/", api.Track.as_view()),
    path("", include(router.urls)),
]
