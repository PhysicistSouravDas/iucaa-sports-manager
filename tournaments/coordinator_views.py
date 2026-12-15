"""Views for the sport-scoped Coordinator Dashboard."""

from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from tournaments.coordinator_forms import CoordinatorLoginForm, MatchUpdateForm
from tournaments.models import Match, MatchChangeLog, Season, Sport


def _allowed_sports(user):
    """Return the Sport queryset this user is allowed to manage."""
    if user.is_superuser:
        return Sport.objects.exclude(scoring_format=Sport.ScoringFormat.TIMED_RACE).order_by(
            'display_order', 'name'
        )
    return user.coordinated_sports.exclude(scoring_format=Sport.ScoringFormat.TIMED_RACE).order_by(
        'display_order', 'name'
    )


def _ensure_coordinator(user):
    sports = _allowed_sports(user)
    if not (user.is_superuser or sports.exists()):
        raise PermissionDenied('You are not assigned to coordinate any sport.')
    return sports


def coordinator_login(request: HttpRequest) -> HttpResponse:
    """Username-or-email login dedicated to sport coordinators."""
    if request.user.is_authenticated and (
        request.user.is_superuser or request.user.coordinated_sports.exists()
    ):
        return redirect('coordinator:dashboard')

    form = CoordinatorLoginForm(request=request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        next_url = request.POST.get('next') or request.GET.get('next') or ''
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect('coordinator:dashboard')

    return render(
        request,
        'tournaments/coordinator/login.html',
        {'form': form, 'next': request.GET.get('next', '')},
    )


@require_POST
def coordinator_logout(request: HttpRequest) -> HttpResponse:
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('coordinator:login')


@login_required(login_url='coordinator:login')
def dashboard(request: HttpRequest) -> HttpResponse:
    """List matches restricted strictly to the coordinator's assigned sport(s)."""
    sports = list(_ensure_coordinator(request.user))
    active_season = Season.objects.filter(is_active=True).first()

    sport_slug = (request.GET.get('sport') or '').strip()
    view_filter = (request.GET.get('filter') or 'today').strip()
    query = (request.GET.get('q') or '').strip()

    allowed_ids = [s.pk for s in sports]
    qs = (
        Match.objects.filter(category__sport_id__in=allowed_ids)
        .select_related('category', 'category__sport', 'side1', 'side2')
        .order_by('scheduled_at', 'match_code', 'pk')
    )
    if active_season is not None:
        qs = qs.filter(category__season=active_season)

    selected_sport = None
    if sport_slug:
        selected_sport = next((s for s in sports if s.slug == sport_slug), None)
        if selected_sport:
            qs = qs.filter(category__sport=selected_sport)

    today = timezone.localdate()
    tz = timezone.get_current_timezone()
    today_start = datetime.combine(today, time.min, tzinfo=tz)
    today_end = today_start + timedelta(days=1)

    if view_filter == 'today':
        qs = qs.filter(scheduled_at__gte=today_start, scheduled_at__lt=today_end)
    elif view_filter == 'live':
        qs = qs.filter(status=Match.Status.LIVE)
    elif view_filter == 'tbd':
        qs = qs.filter(Q(side1__isnull=True) | Q(side2__isnull=True))
    elif view_filter == 'upcoming':
        qs = qs.filter(
            scheduled_at__gte=today_start,
            status__in=[Match.Status.SCHEDULED, Match.Status.RESCHEDULED, Match.Status.LIVE],
        )
    elif view_filter == 'completed':
        qs = qs.filter(status__in=[Match.Status.COMPLETED, Match.Status.WALKOVER]).order_by(
            '-scheduled_at', 'match_code'
        )

    if query:
        qs = qs.filter(
            Q(match_code__icontains=query)
            | Q(side1__name__icontains=query)
            | Q(side2__name__icontains=query)
            | Q(side1_label__icontains=query)
            | Q(side2_label__icontains=query)
            | Q(category__name__icontains=query)
            | Q(group_name__icontains=query)
        )

    matches = list(qs[:150])

    return render(
        request,
        'tournaments/coordinator/dashboard.html',
        {
            'season': active_season,
            'sports': sports,
            'selected_sport': selected_sport,
            'view_filter': view_filter,
            'query': query,
            'today_date': today,
            'matches': matches,
        },
    )


@login_required(login_url='coordinator:login')
@require_POST
def quick_toggle_live(request: HttpRequest, match_id: int) -> HttpResponse:
    """One-tap Go LIVE / Stop LIVE button for courtside use."""
    sports = _ensure_coordinator(request.user)
    match = get_object_or_404(
        Match.objects.select_related('category__sport'),
        pk=match_id,
        category__sport__in=sports,
    )

    old_status = match.status
    if match.status == Match.Status.LIVE:
        match.status = Match.Status.SCHEDULED
        action = 'stop_live'
        msg = f'{match.match_code or match} set back to Scheduled.'
    elif match.status in (Match.Status.SCHEDULED, Match.Status.RESCHEDULED):
        match.status = Match.Status.LIVE
        action = 'go_live'
        msg = f'{match.match_code or match} is now LIVE.'
    else:
        messages.warning(request, 'Only Scheduled or Rescheduled matches can be toggled LIVE.')
        return redirect('coordinator:dashboard')

    match.save(update_fields=['status', 'updated_at'])
    MatchChangeLog.objects.create(
        match=match,
        changed_by=request.user,
        action=action,
        details={'status': {'from': old_status, 'to': match.status}},
    )
    messages.success(request, msg)

    next_url = request.POST.get('next') or ''
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect('coordinator:dashboard')


@login_required(login_url='coordinator:login')
def match_edit(request: HttpRequest, match_id: int) -> HttpResponse:
    """Edit score, winner, status, schedule, venue, reason, or TBD sides."""
    sports = _ensure_coordinator(request.user)
    match = get_object_or_404(
        Match.objects.select_related('category', 'category__sport', 'side1', 'side2'),
        pk=match_id,
        category__sport__in=sports,
    )

    form = MatchUpdateForm(request.POST or None, match=match)

    if request.method == 'POST' and form.is_valid():
        cd = form.cleaned_data
        before = {
            'status': match.status,
            'winner_side': match.winner_side,
            'score_summary': match.score_summary,
            'scheduled_at': match.scheduled_at.isoformat() if match.scheduled_at else None,
            'venue': match.venue,
            'status_reason': match.status_reason,
            'side1': match.side1.display_name if match.side1 else None,
            'side2': match.side2.display_name if match.side2 else None,
        }

        match.status = cd['status']
        match.winner_side = cd['winner_side']
        match.score_data = cd['computed_score_data']
        match.score_summary = cd['computed_score_summary']
        match.scheduled_at = cd['scheduled_at']
        match.venue = (cd['venue'] or '').strip()
        match.status_reason = (cd['status_reason'] or '').strip()
        match.side1 = cd['side1']
        match.side2 = cd['side2']
        match.save()

        after = {
            'status': match.status,
            'winner_side': match.winner_side,
            'score_summary': match.score_summary,
            'scheduled_at': match.scheduled_at.isoformat() if match.scheduled_at else None,
            'venue': match.venue,
            'status_reason': match.status_reason,
            'side1': match.side1.display_name if match.side1 else None,
            'side2': match.side2.display_name if match.side2 else None,
        }
        diff = {k: {'from': before[k], 'to': after[k]} for k in before if before[k] != after[k]}

        if diff:
            if 'status' in diff and after['status'] == Match.Status.CANCELLED:
                action = 'cancel_match'
            elif 'scheduled_at' in diff or after['status'] == Match.Status.RESCHEDULED:
                action = 'reschedule_match'
            elif 'score_summary' in diff or 'winner_side' in diff:
                action = 'update_score'
            elif 'side1' in diff or 'side2' in diff:
                action = 'assign_players'
            else:
                action = 'update_match'

            MatchChangeLog.objects.create(
                match=match,
                changed_by=request.user,
                action=action,
                details=diff,
            )
            messages.success(request, f'Saved changes to {match.match_code or match}.')
        else:
            messages.info(request, 'No changes detected.')

        return redirect('coordinator:match-edit', match_id=match.pk)

    recent_logs = list(match.change_logs.select_related('changed_by')[:6])

    return render(
        request,
        'tournaments/coordinator/match_edit.html',
        {
            'match': match,
            'form': form,
            'scoring_format': match.category.sport.scoring_format,
            'set_rows': [
                (i, form[f'set{i}_p1'], form[f'set{i}_p2'])
                for i in range(1, 6)
            ],
            'recent_logs': recent_logs,
        },
    )

