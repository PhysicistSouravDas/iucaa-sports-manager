"""Django admin configuration for tournaments."""

from django.contrib import admin

from .models import (
    Category,
    Competitor,
    MarathonEntry,
    Match,
    MatchChangeLog,
    Season,
    Sport,
)


@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'start_date', 'end_date')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Sport)
class SportAdmin(admin.ModelAdmin):
    list_display = ('name', 'scoring_format', 'display_order')
    search_fields = ('name',)
    filter_horizontal = ('coordinators',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'sport',
        'season',
        'age_group',
        'gender',
        'event_format',
        'distance_label',
        'display_order',
    )
    list_filter = ('season', 'sport', 'age_group', 'gender', 'event_format')
    search_fields = ('name', 'sport__name')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Competitor)
class CompetitorAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'category', 'group_name')
    list_filter = ('category__season', 'category__sport', 'category')
    search_fields = ('name', 'players__full_name')
    autocomplete_fields = ('category', 'players')


@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = (
        'match_code',
        'category',
        'stage',
        'scheduled_at',
        'side1',
        'side2',
        'status',
        'score_summary',
    )
    list_filter = ('category__season', 'category__sport', 'status', 'stage')
    search_fields = (
        'match_code',
        'side1__name',
        'side2__name',
        'side1_label',
        'side2_label',
    )
    autocomplete_fields = ('category', 'side1', 'side2')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(MatchChangeLog)
class MatchChangeLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'match', 'action', 'changed_by')
    list_filter = ('action', 'created_at')
    readonly_fields = ('match', 'changed_by', 'action', 'details', 'created_at')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MarathonEntry)
class MarathonEntryAdmin(admin.ModelAdmin):
    list_display = (
        'player',
        'category',
        'bib_number',
        'status',
        'finish_time',
        'rank',
    )
    list_filter = ('category__season', 'category', 'status')
    search_fields = ('player__full_name', 'bib_number')
    autocomplete_fields = ('category', 'player')
    readonly_fields = ('created_at', 'updated_at')

