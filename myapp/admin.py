from django.contrib import admin

from .models import Announcement, Episode, Movie, Profile, Purchase


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "balance", "phone")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email", "phone")


class EpisodeInline(admin.TabularInline):
    model = Episode
    extra = 1


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    fields = (
        "title",
        "description",
        "poster",
        "genre",
        "content_type",
        "release_year",
        "price",
        "duration_minutes",
        "video",
        "trailer_file",
        "is_published",
        "is_recommended",
        "is_announcement",
        "season_count_display",
        "episode_count_display",
    )
    list_display = (
        "title",
        "content_type",
        "genre",
        "release_year",
        "price",
        "season_count_display",
        "episode_count_display",
        "is_published",
        "is_recommended",
        "is_announcement",
    )
    readonly_fields = ("season_count_display", "episode_count_display")
    list_filter = (
        "content_type",
        "genre",
        "release_year",
        "is_published",
        "is_recommended",
        "is_announcement",
    )
    search_fields = ("title", "description")
    inlines = [EpisodeInline]

    @admin.display(description="Seasons")
    def season_count_display(self, obj):
        return obj.season_count

    @admin.display(description="Episodes")
    def episode_count_display(self, obj):
        return obj.episode_count


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ("movie", "season_number", "episode_number", "title")
    list_filter = ("movie", "season_number")
    search_fields = ("movie__title", "title", "description")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "movie", "is_active", "published_at")
    list_filter = ("is_active", "published_at")
    search_fields = ("title", "text", "movie__title")


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ("user", "movie", "price", "purchased_at")
    list_filter = ("purchased_at", "movie__content_type")
    search_fields = ("user__username", "movie__title")
