from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse


class Profile(models.Model):
    class Role(models.TextChoices):
        CLIENT = "client", "Клиент"
        EMPLOYEE = "employee", "Сотрудник"
        ADMIN = "admin", "Администратор"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CLIENT,
    )
    balance = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.FileField(upload_to="avatars/", blank=True, null=True)

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"

    def __str__(self):
        return f"Профиль {self.user.username}"


class Movie(models.Model):
    class Genre(models.TextChoices):
        ACTION = "action", "Экшен"
        COMEDY = "comedy", "Комедия"
        DRAMA = "drama", "Драма"
        FANTASY = "fantasy", "Фэнтези"
        HORROR = "horror", "Хоррор"
        SCIFI = "sci_fi", "Sci-Fi"
        DETECTIVE = "detective", "Детектив"
        ANIMATION = "animation", "Анимация"

    class ContentType(models.TextChoices):
        MOVIE = "movie", "Фильм"
        SERIES = "series", "Сериал"

    title = models.CharField(max_length=255, verbose_name="Заголовок")
    description = models.TextField(verbose_name="Описание")
    poster = models.FileField(
        upload_to="posters/",
        blank=True,
        null=True,
        verbose_name="Изображения",
    )
    genre = models.CharField(
        max_length=30,
        choices=Genre.choices,
        verbose_name="Жанр",
    )
    content_type = models.CharField(
        max_length=20,
        choices=ContentType.choices,
        verbose_name="Тип контента",
    )
    release_year = models.PositiveIntegerField(verbose_name="Год выхода")
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        verbose_name="Цена просмотра",
    )
    duration_minutes = models.PositiveIntegerField(
        blank=True,
        null=True,
        verbose_name="Длина в минутах",
        help_text="Используется для фильмов",
    )
    video = models.FileField(
        upload_to="videos/",
        blank=True,
        null=True,
        verbose_name="Файл фильма",
        help_text="Полный фильм, доступный после покупки",
    )
    trailer_file = models.FileField(
        upload_to="trailers/",
        blank=True,
        null=True,
        verbose_name="Файл трейлера",
        help_text="Опциональный трейлер",
    )
    is_published = models.BooleanField(default=True, verbose_name="Опубликовано?")
    is_recommended = models.BooleanField(default=False, verbose_name="Рекомендуется?")
    is_announcement = models.BooleanField(default=False, verbose_name="Анонс?")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "title"]
        verbose_name = "Фильм или сериал"
        verbose_name_plural = "Фильмы и сериалы"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("movie_detail", kwargs={"pk": self.pk})

    @property
    def episode_count(self):
        return self.episodes.count()

    @property
    def season_count(self):
        return self.episodes.values("season_number").distinct().count()


class Episode(models.Model):
    movie = models.ForeignKey(
        Movie,
        on_delete=models.CASCADE,
        related_name="episodes",
        limit_choices_to={"content_type": Movie.ContentType.SERIES},
        verbose_name="Эпизоды",
    )
    season_number = models.PositiveIntegerField(verbose_name="Номер сезона")
    episode_number = models.PositiveIntegerField(verbose_name="Номер эпизода")
    title = models.CharField(max_length=255, verbose_name="Заголовок эпизода")
    description = models.TextField(blank=True, verbose_name="Описание")
    video = models.FileField(
        upload_to="episodes/",
        blank=True,
        null=True,
        verbose_name="Видео эпизода",
    )

    class Meta:
        ordering = ["season_number", "episode_number"]
        unique_together = ("movie", "season_number", "episode_number")
        verbose_name = "Эпизоды"
        verbose_name_plural = "Эпизоды"

    def __str__(self):
        return (
            f"{self.movie.title}: "
            f"сезон {self.season_number}, эпизод {self.episode_number}"
        )


class Announcement(models.Model):
    title = models.CharField(max_length=255, verbose_name="Title")
    text = models.TextField(verbose_name="Text")
    image = models.FileField(
        upload_to="announcements/",
        blank=True,
        null=True,
        verbose_name="Изображение",
    )
    movie = models.ForeignKey(
        Movie,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="announcements",
        verbose_name="Связанный контент",
    )
    is_active = models.BooleanField(default=True, verbose_name="Доступен?")
    published_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-published_at"]
        verbose_name = "Анонсы"
        verbose_name_plural = "Анонсы"

    def __str__(self):
        return self.title


class Purchase(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="purchases",
        verbose_name="Пользователь",
    )
    movie = models.ForeignKey(
        Movie,
        on_delete=models.CASCADE,
        related_name="purchases",
        verbose_name="Фильм или сериал",
    )
    price = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="Price")
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-purchased_at"]
        unique_together = ("user", "movie")
        verbose_name = "Покупки"
        verbose_name_plural = "покупки"

    def __str__(self):
        return f"{self.user.username} купил {self.movie.title}"
