"""URL routes for the Coordinator Dashboard (/coordinator/)."""

from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from tournaments.coordinator_views import (
    coordinator_login,
    coordinator_logout,
    dashboard,
    match_edit,
    quick_toggle_live,
)

app_name = 'coordinator'

urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('login/', coordinator_login, name='login'),
    path('logout/', coordinator_logout, name='logout'),
    path('match/<int:match_id>/', match_edit, name='match-edit'),
    path('match/<int:match_id>/toggle-live/', quick_toggle_live, name='toggle-live'),
    path(
        'change-password/',
        auth_views.PasswordChangeView.as_view(
            template_name='tournaments/coordinator/password_change.html',
            success_url=reverse_lazy('coordinator:dashboard'),
        ),
        name='password-change',
    ),
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='tournaments/coordinator/password_reset.html',
            email_template_name='tournaments/coordinator/password_reset_email.txt',
            subject_template_name='tournaments/coordinator/password_reset_subject.txt',
            success_url=reverse_lazy('coordinator:password-reset-done'),
        ),
        name='password-reset',
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='tournaments/coordinator/password_reset_done.html',
        ),
        name='password-reset-done',
    ),
    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='tournaments/coordinator/password_reset_confirm.html',
            success_url=reverse_lazy('coordinator:password-reset-complete'),
        ),
        name='password-reset-confirm',
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='tournaments/coordinator/password_reset_complete.html',
        ),
        name='password-reset-complete',
    ),
]

