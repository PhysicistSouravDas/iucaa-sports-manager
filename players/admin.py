"""Django admin configuration for players."""

from django.contrib import admin

from .models import Player


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'gender',
        'reported_age',
        'contact_email',
        'is_minor',
        'is_public_profile',
    )
    list_filter = ('gender', 'is_minor', 'is_public_profile')
    search_fields = ('full_name', 'contact_email', 'phone', 'guardian_name')
    readonly_fields = ('created_at', 'updated_at')
    prepopulated_fields = {'slug': ('full_name',)}

