from django.contrib.auth.views import LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("catalog/", views.catalog, name="catalog"),
    path("catalog/<int:pk>/", views.movie_detail, name="movie_detail"),
    path("catalog/<int:pk>/buy/", views.buy_movie, name="buy_movie"),
    path("catalog/<int:pk>/watch/", views.watch_movie, name="watch_movie"),
    path("catalog/<int:pk>/video/", views.stream_movie_video, name="stream_movie_video"),
    path(
        "catalog/<int:pk>/trailer/",
        views.stream_movie_trailer,
        name="stream_movie_trailer",
    ),
    path("episodes/<int:pk>/watch/", views.watch_episode, name="watch_episode"),
    path(
        "episodes/<int:pk>/video/",
        views.stream_episode_video,
        name="stream_episode_video",
    ),
    path("register/", views.register, name="register"),
    path("login/", views.CinemaLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("profile/top-up/", views.top_up_balance, name="top_up_balance"),
]
