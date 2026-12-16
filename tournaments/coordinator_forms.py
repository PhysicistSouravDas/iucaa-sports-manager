"""Forms for the sport-scoped Coordinator Dashboard."""

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.utils import timezone

from tournaments.models import Competitor, Match, Sport

User = get_user_model()


class CoordinatorLoginForm(forms.Form):
    """Authenticate a coordinator using either username or email."""

    identifier = forms.CharField(
        label='Username or Email',
        max_length=150,
        widget=forms.TextInput(attrs={'autocomplete': 'username', 'autofocus': True}),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        identifier = (cleaned.get('identifier') or '').strip()
        password = cleaned.get('password') or ''
        if not identifier or not password:
            return cleaned

        user = authenticate(self.request, username=identifier, password=password)
        if user is None and '@' in identifier:
            matches = list(User.objects.filter(email__iexact=identifier, is_active=True)[:2])
            if len(matches) == 1:
                user = authenticate(self.request, username=matches[0].username, password=password)

        if user is None:
            raise forms.ValidationError('Invalid username/email or password.')

        if not (user.is_superuser or user.coordinated_sports.exists()):
            raise forms.ValidationError(
                'This account is not assigned as a coordinator for any sport.'
            )

        self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache


class MatchUpdateForm(forms.Form):
    """Sport-aware match update form (no delete capability)."""

    status = forms.ChoiceField(choices=Match.Status.choices, label='Match Status')
    winner_side = forms.ChoiceField(required=False, label='Winner')
    scheduled_at = forms.DateTimeField(
        required=False,
        label='Date & Time (IST)',
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            attrs={'type': 'datetime-local'},
            format='%Y-%m-%dT%H:%M',
        ),
    )
    venue = forms.CharField(
        required=False,
        max_length=80,
        label='Board / Court / Venue',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Board-1, Court 1'}),
    )
    status_reason = forms.CharField(
        required=False,
        max_length=255,
        label='Public Note / Reason (optional)',
        widget=forms.TextInput(
            attrs={'placeholder': 'Shown publicly for reschedules, cancellations, or walkovers'}
        ),
    )
    side1 = forms.ModelChoiceField(
        queryset=Competitor.objects.none(),
        required=False,
        empty_label='— TBD (Unassigned) —',
        label='Side 1',
    )
    side2 = forms.ModelChoiceField(
        queryset=Competitor.objects.none(),
        required=False,
        empty_label='— TBD (Unassigned) —',
        label='Side 2',
    )

    # Generic summary fallback (used for Cricket / Chess / custom override)
    score_summary = forms.CharField(
        required=False,
        max_length=120,
        label='Score Summary',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 1 - 0 or 92/4 (8 ov) vs 88/6 (8 ov)'}),
    )

    # Carrom points & margin
    points_1 = forms.IntegerField(required=False, min_value=0, max_value=999, label='Side 1 Points')
    points_2 = forms.IntegerField(required=False, min_value=0, max_value=999, label='Side 2 Points')
    margin_1 = forms.IntegerField(required=False, min_value=-999, max_value=999, label='Side 1 Margin')
    margin_2 = forms.IntegerField(required=False, min_value=-999, max_value=999, label='Side 2 Margin')

    # Football goals
    goals_1 = forms.IntegerField(required=False, min_value=0, max_value=99, label='Side 1 Goals')
    goals_2 = forms.IntegerField(required=False, min_value=0, max_value=99, label='Side 2 Goals')
    penalties = forms.CharField(
        required=False,
        max_length=30,
        label='Penalties (optional)',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. 4-3'}),
    )

    # Badminton / Table Tennis sets (up to 5 sets for TT knockouts)
    set1_p1 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set1_p2 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set2_p1 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set2_p2 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set3_p1 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set3_p2 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set4_p1 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set4_p2 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set5_p1 = forms.IntegerField(required=False, min_value=0, max_value=99)
    set5_p2 = forms.IntegerField(required=False, min_value=0, max_value=99)

    def __init__(self, *args, match: Match, **kwargs):
        self.match = match
        self.scoring_format = match.category.sport.scoring_format

        if 'initial' not in kwargs:
            kwargs['initial'] = self._build_initial(match)

        super().__init__(*args, **kwargs)

        cat_competitors = Competitor.objects.filter(category=match.category).order_by(
            'group_name', 'name'
        )
        self.fields['side1'].queryset = cat_competitors
        self.fields['side2'].queryset = cat_competitors

        s1_label = match.side1.display_name if match.side1 else (match.side1_label or 'Side 1')
        s2_label = match.side2.display_name if match.side2 else (match.side2_label or 'Side 2')
        draw_label = (
            '1–1 Split (Both won 1 round)'
            if self.scoring_format == Sport.ScoringFormat.POINTS
            else 'Draw / Tie'
        )
        self.fields['winner_side'].choices = [
            ('', '— Not decided yet —'),
            (str(Match.WinnerSide.SIDE_1), f'Side 1: {s1_label}'),
            (str(Match.WinnerSide.SIDE_2), f'Side 2: {s2_label}'),
            (str(Match.WinnerSide.DRAW), draw_label),
        ]

    @staticmethod
    def _build_initial(match: Match) -> dict:
        data = match.score_data if isinstance(match.score_data, dict) else {}
        local_dt = timezone.localtime(match.scheduled_at) if match.scheduled_at else None

        initial = {
            'status': match.status,
            'winner_side': '' if match.winner_side is None else str(match.winner_side),
            'scheduled_at': local_dt.strftime('%Y-%m-%dT%H:%M') if local_dt else '',
            'venue': match.venue,
            'status_reason': match.status_reason,
            'side1': match.side1_id,
            'side2': match.side2_id,
            'score_summary': match.score_summary,
            'points_1': data.get('p1'),
            'points_2': data.get('p2'),
            'margin_1': data.get('m1'),
            'margin_2': data.get('m2'),
            'goals_1': data.get('goals_1'),
            'goals_2': data.get('goals_2'),
            'penalties': data.get('penalties', ''),
        }
        sets = data.get('sets') or []
        for idx, pair in enumerate(sets[:5], start=1):
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                initial[f'set{idx}_p1'] = pair[0]
                initial[f'set{idx}_p2'] = pair[1]
        return initial

    def clean_winner_side(self):
        raw = self.cleaned_data.get('winner_side', '')
        return None if raw == '' else int(raw)

    def clean(self):
        cleaned = super().clean()
        side1 = cleaned.get('side1')
        side2 = cleaned.get('side2')
        status = cleaned.get('status')
        winner_side = cleaned.get('winner_side')

        if side1 and side2 and side1 == side2:
            self.add_error('side2', 'Side 1 and Side 2 cannot be the same player/team.')

        score_data = {}
        score_summary = (cleaned.get('score_summary') or '').strip()

        if self.scoring_format == Sport.ScoringFormat.SETS:
            sets = []
            for idx in range(1, 6):
                a = cleaned.get(f'set{idx}_p1')
                b = cleaned.get(f'set{idx}_p2')
                if (a is None) ^ (b is None):
                    raise forms.ValidationError(f'Set {idx}: please enter scores for both sides.')
                if a is not None and b is not None:
                    sets.append([a, b])
            if sets:
                score_data = {'sets': sets}
                score_summary = ', '.join(f'{a}-{b}' for a, b in sets)
                # Auto-infer winner on Completed if coordinator did not pick manually
                if status == Match.Status.COMPLETED and winner_side is None:
                    w1 = sum(1 for a, b in sets if a > b)
                    w2 = sum(1 for a, b in sets if b > a)
                    if w1 > w2:
                        winner_side = Match.WinnerSide.SIDE_1
                        cleaned['winner_side'] = winner_side
                    elif w2 > w1:
                        winner_side = Match.WinnerSide.SIDE_2
                        cleaned['winner_side'] = winner_side
            else:
                score_summary = ''

        elif self.scoring_format == Sport.ScoringFormat.POINTS:
            p1 = cleaned.get('points_1')
            p2 = cleaned.get('points_2')
            m1 = cleaned.get('margin_1')
            m2 = cleaned.get('margin_2')
            if (p1 is None) ^ (p2 is None):
                raise forms.ValidationError('Enter points for both sides, or leave both blank')
            if p1 is not None and p2 is not None:
                score_data['p1'] = p1
                score_data['p2'] = p2
                score_summary = f'{p1} - {p2}'
            else:
                score_summary = ''

            if m1 is not None:
                score_data['m1'] = m1
            if m2 is not None:
                score_data['m2'] = m2

            if m1 is not None and m2 is not None:
                margin_str = f'Margin: {m1} / {m2}'
            elif m1 is not None:
                margin_str = f'Margin: {m1}'
            elif m2 is not None:
                margin_str = f'Margin: {m2}'
            else:
                margin_str = ''

            if margin_str:
                score_summary = f'{score_summary} ({margin_str})' if score_summary else margin_str

        elif self.scoring_format == Sport.ScoringFormat.GOALS:
            g1 = cleaned.get('goals_1')
            g2 = cleaned.get('goals_2')
            pens = (cleaned.get('penalties') or '').strip()
            if (g1 is None) ^ (g2 is None):
                raise forms.ValidationError('Enter goals for both teams, or leave both blank.')
            if g1 is not None and g2 is not None:
                score_data = {'goals_1': g1, 'goals_2': g2}
                score_summary = f'{g1} - {g2}'
                if pens:
                    score_data['penalties'] = pens
                    score_summary = f'{score_summary} (Pen: {pens})'
                if status == Match.Status.COMPLETED and winner_side is None:
                    if g1 > g2:
                        winner_side = Match.WinnerSide.SIDE_1
                        cleaned['winner_side'] = winner_side
                    elif g2 > g1:
                        winner_side = Match.WinnerSide.SIDE_2
                        cleaned['winner_side'] = winner_side
                    elif not pens:
                        winner_side = Match.WinnerSide.DRAW
                        cleaned['winner_side'] = winner_side
            else:
                score_summary = ''

        if status == Match.Status.COMPLETED:
            if not (side1 and side2):
                raise forms.ValidationError(
                    'Assign both Side 1 and Side 2 before marking a match as Completed.'
                )
            if winner_side is None:
                raise forms.ValidationError(
                    'Select the Winner (or Draw) when marking a match as Completed.'
                )

        if status == Match.Status.WALKOVER and winner_side not in (
            Match.WinnerSide.SIDE_1,
            Match.WinnerSide.SIDE_2,
        ):
            raise forms.ValidationError('Select which side won the Walkover.')

        if status in (Match.Status.SCHEDULED, Match.Status.RESCHEDULED, Match.Status.CANCELLED):
            cleaned['winner_side'] = None

        cleaned['computed_score_data'] = score_data
        cleaned['computed_score_summary'] = score_summary
        return cleaned

