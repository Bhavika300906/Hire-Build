from django.urls import path

from . import views

ROUTES = [
    ("health", views.health),
    ("auth/signup", views.auth_signup),
    ("auth/login", views.auth_login),
    ("auth/guest", views.auth_guest),
    ("auth/me", views.auth_me),
    ("profile", views.user_profile),
    ("resume/parse", views.resume_parse),
    ("ideas/generate", views.ideas_generate),
    ("ideas/chat", views.ideas_chat),
    ("blueprints/generate", views.blueprints_generate),
    ("sessions", views.sessions_collection),
    ("sessions/<str:session_id>", views.session_detail),
    ("sessions/<str:session_id>/chat", views.session_chat),
    ("sessions/<str:session_id>/export", views.session_export),
]

# Register each route with and without a trailing slash to prevent POST 301 redirects.
urlpatterns = [
    path(suffix, view, name=None if suffix.endswith("/") else view.__name__)
    for route, view in ROUTES
    for suffix in (route, f"{route}/")
]
