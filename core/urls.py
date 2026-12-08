from django.urls import path, re_path

from . import views

L = r"(?P<lang>uz|ru|en)"

urlpatterns = [
    path("", views.root),
    path("robots.txt", views.robots),
    path("sitemap.xml", views.sitemap),
    path("preview/<str:kind>/<slug:slug>/", views.preview, name="preview"),
    re_path(rf"^{L}/$", views.home, name="home"),
    re_path(rf"^{L}/blog/$", views.blog_list, name="blog"),
    re_path(rf"^{L}/blog/(?P<slug>[-\w]+)/$", views.article_detail, name="article"),
    re_path(rf"^{L}/projects/(?P<slug>[-\w]+)/$", views.project_detail, name="project"),
    re_path(rf"^{L}/p/(?P<slug>[-\w]+)/$", views.page_detail, name="page"),
]
