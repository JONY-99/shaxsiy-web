from django.urls import path

from . import panel

urlpatterns = [
    path("kanban/", panel.kanban, name="panel_kanban"),
    path("kanban/move/", panel.kanban_move, name="panel_kanban_move"),
    path("search/", panel.search, name="panel_search"),
    path("analytics/", panel.analytics, name="panel_analytics"),
    path("health/", panel.health, name="panel_health"),
    path("backup/run/", panel.backup_run, name="panel_backup_run"),
    path("backup/<int:pk>/download/", panel.backup_download, name="panel_backup_download"),
]
