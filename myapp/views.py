import mimetypes
import os
import re
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import FileResponse, Http404, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BalanceTopUpForm, ProfileUpdateForm, RegisterForm, UserUpdateForm
from .models import Announcement, Episode, Movie, Profile, Purchase


RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


def get_profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def user_has_access(user, movie):
    return Purchase.objects.filter(user=user, movie=movie).exists()


def file_iterator(path, offset=0, length=None, chunk_size=8192):
    with open(path, "rb") as video_file:
        video_file.seek(offset)
        remaining = length

        while True:
            if remaining is not None and remaining <= 0:
                break

            read_size = chunk_size if remaining is None else min(chunk_size, remaining)
            data = video_file.read(read_size)

            if not data:
                break

            if remaining is not None:
                remaining -= len(data)

            yield data


def range_file_response(request, field_file):
    if not field_file:
        raise Http404("Video file was not uploaded.")

    path = field_file.path

    if not os.path.exists(path):
        raise Http404("Video file does not exist.")

    file_size = os.path.getsize(path)
    content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    range_header = request.headers.get("Range", "").strip()
    range_match = RANGE_RE.match(range_header)

    if range_match:
        first_byte, last_byte = range_match.groups()

        if first_byte == "" and last_byte == "":
            raise Http404("Invalid range request.")

        if first_byte == "":
            suffix_length = int(last_byte)
            start = max(file_size - suffix_length, 0)
            end = file_size - 1
        else:
            start = int(first_byte)
            end = int(last_byte) if last_byte else file_size - 1

        end = min(end, file_size - 1)

        if start > end or start >= file_size:
            response = StreamingHttpResponse(status=416, content_type=content_type)
            response["Content-Range"] = f"bytes */{file_size}"
            response["Accept-Ranges"] = "bytes"
            return response

        length = end - start + 1
        response = StreamingHttpResponse(
            file_iterator(path, start, length),
            status=206,
            content_type=content_type,
        )
        response["Content-Length"] = str(length)
        response["Content-Range"] = f"bytes {start}-{end}/{file_size}"
        response["Accept-Ranges"] = "bytes"
        return response

    response = FileResponse(open(path, "rb"), content_type=content_type)
    response["Content-Length"] = str(file_size)
    response["Accept-Ranges"] = "bytes"
    return response


def home(request):
    announcements = Announcement.objects.filter(is_active=True)[:4]
    recommended = Movie.objects.filter(is_published=True, is_recommended=True)[:6]
    upcoming = Movie.objects.filter(is_published=True, is_announcement=True)[:4]
    latest = Movie.objects.filter(is_published=True)[:8]
    return render(
        request,
        "myapp/home.html",
        {
            "announcements": announcements,
            "recommended": recommended,
            "upcoming": upcoming,
            "latest": latest,
        },
    )


@login_required
def catalog(request):
    movies = Movie.objects.filter(is_published=True)
    content_type = request.GET.get("type", "")
    genre = request.GET.get("genre", "")
    search = request.GET.get("search", "").strip()
    sort = request.GET.get("sort", "")

    if content_type:
        movies = movies.filter(content_type=content_type)

    if genre:
        movies = movies.filter(genre=genre)

    if search:
        movies = movies.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )

    if sort == "price":
        movies = movies.order_by("price", "title")
    elif sort == "year":
        movies = movies.order_by("-release_year", "title")
    elif sort == "title":
        movies = movies.order_by("title")

    return render(
        request,
        "myapp/catalog.html",
        {
            "movies": movies,
            "genres": Movie.Genre.choices,
            "content_types": Movie.ContentType.choices,
            "selected_type": content_type,
            "selected_genre": genre,
            "search": search,
            "sort": sort,
        },
    )


@login_required
def movie_detail(request, pk):
    movie = get_object_or_404(Movie, pk=pk, is_published=True)
    has_purchase = Purchase.objects.filter(user=request.user, movie=movie).exists()

    return render(
        request,
        "myapp/movie_detail.html",
        {
            "movie": movie,
            "has_purchase": has_purchase,
            "episodes": movie.episodes.all(),
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("profile")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Регистрация прошла успешно.")
            return redirect("profile")
    else:
        form = RegisterForm()

    return render(request, "myapp/register.html", {"form": form})


class CinemaLoginView(LoginView):
    template_name = "myapp/login.html"


@login_required
def profile(request):
    profile_obj = get_profile(request.user)
    purchases = (
        Purchase.objects.filter(user=request.user)
        .select_related("movie")
        .order_by("-purchased_at")
    )
    return render(
        request,
        "myapp/profile.html",
        {
            "profile": profile_obj,
            "purchases": purchases,
        },
    )


@login_required
def edit_profile(request):
    profile_obj = get_profile(request.user)

    if request.method == "POST":
        user_form = UserUpdateForm(request.POST, instance=request.user)
        profile_form = ProfileUpdateForm(
            request.POST,
            request.FILES,
            instance=profile_obj,
        )
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, "Профиль обновлен.")
            return redirect("profile")
    else:
        user_form = UserUpdateForm(instance=request.user)
        profile_form = ProfileUpdateForm(instance=profile_obj)

    return render(
        request,
        "myapp/edit_profile.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
        },
    )


@login_required
def top_up_balance(request):
    profile_obj = get_profile(request.user)

    if request.method == "POST":
        form = BalanceTopUpForm(request.POST)
        if form.is_valid():
            profile_obj.balance += form.cleaned_data["amount"]
            profile_obj.save(update_fields=["balance"])
            messages.success(request, "Баланс пополнен.")
            return redirect("profile")
    else:
        form = BalanceTopUpForm(initial={"amount": Decimal("500.00")})

    return render(request, "myapp/top_up_balance.html", {"form": form})


@login_required
def buy_movie(request, pk):
    movie = get_object_or_404(Movie, pk=pk, is_published=True)
    profile_obj = get_profile(request.user)

    if Purchase.objects.filter(user=request.user, movie=movie).exists():
        messages.info(request, "Этот контент уже куплен.")
        return redirect("movie_detail", pk=movie.pk)

    if request.method != "POST":
        return render(
            request,
            "myapp/buy_movie.html",
            {
                "movie": movie,
                "profile": profile_obj,
            },
        )

    if profile_obj.balance < movie.price:
        messages.error(request, "Недостаточно средств на балансе.")
        return redirect("top_up_balance")

    try:
        with transaction.atomic():
            profile_obj.balance -= movie.price
            profile_obj.save(update_fields=["balance"])
            Purchase.objects.create(
                user=request.user,
                movie=movie,
                price=movie.price,
            )
    except IntegrityError:
        messages.info(request, "Этот контент уже куплен.")
    else:
        messages.success(request, "Покупка успешно оформлена.")

    return redirect("movie_detail", pk=movie.pk)


@login_required
def watch_movie(request, pk):
    movie = get_object_or_404(Movie, pk=pk, is_published=True)

    if not user_has_access(request.user, movie):
        messages.error(request, "Для просмотра нужно купить доступ.")
        return redirect("movie_detail", pk=movie.pk)

    return render(request, "myapp/watch_movie.html", {"movie": movie})


@login_required
def watch_episode(request, pk):
    episode = get_object_or_404(Episode.objects.select_related("movie"), pk=pk)
    movie = episode.movie

    if not user_has_access(request.user, movie):
        messages.error(request, "Для просмотра серии нужно купить доступ к сериалу.")
        return redirect("movie_detail", pk=movie.pk)

    return render(
        request,
        "myapp/watch_episode.html",
        {
            "episode": episode,
            "movie": movie,
        },
    )


@login_required
def stream_movie_video(request, pk):
    movie = get_object_or_404(Movie, pk=pk, is_published=True)

    if not user_has_access(request.user, movie):
        raise Http404("Video is available only after purchase.")

    return range_file_response(request, movie.video)


@login_required
def stream_movie_trailer(request, pk):
    movie = get_object_or_404(Movie, pk=pk, is_published=True)
    return range_file_response(request, movie.trailer_file)


@login_required
def stream_episode_video(request, pk):
    episode = get_object_or_404(Episode.objects.select_related("movie"), pk=pk)

    if not user_has_access(request.user, episode.movie):
        raise Http404("Video is available only after purchase.")

    return range_file_response(request, episode.video)
