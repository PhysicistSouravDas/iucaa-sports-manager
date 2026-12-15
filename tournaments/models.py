"""Multi-season tournament, match, and marathon models."""

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Season(models.Model):
    """Annual edition of IASE (e.g., 2026-27)."""

    name = models.CharField(max_length=32, unique=True)
    slug = models.SlugField(max_length=40, unique=True, blank=True)
    is_active = models.BooleanField(default=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['-name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Sport(models.Model):
    """Sport definition and coordinator access mapping."""

    class ScoringFormat(models.TextChoices):
        SETS = 'sets', 'Sets (Badminton / Table Tennis)'
        GOALS = 'goals', 'Goals (Football)'
        INNINGS = 'innings', 'Innings (Cricket)'
        POINTS = 'points', 'Points (Carrom)'
        RESULT_ONLY = 'result_only', 'Win / Draw / Loss (Chess)'
        TIMED_RACE = 'timed_race', 'Timed Race (Marathon)'

    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=60, unique=True, blank=True)
    scoring_format = models.CharField(
        max_length=20,
        choices=ScoringFormat.choices,
        default=ScoringFormat.SETS,
    )
    coordinators = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='coordinated_sports',
    )
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class Category(models.Model):
    """Division within a sport & season (age, gender, singles/doubles/team)."""

    class AgeGroup(models.TextChoices):
        OPEN = 'open', 'Open'
        JUNIOR = 'junior', 'Junior'
        SENIOR = 'senior', 'Senior'
        VETERAN = 'veteran', 'Veteran'
        CUSTOM = 'custom', 'Custom / Star Category'

    class GenderDivision(models.TextChoices):
        OPEN = 'open', 'Open'
        MEN = 'men', 'Men'
        WOMEN = 'women', 'Women'
        BOYS = 'boys', 'Boys'
        GIRLS = 'girls', 'Girls'
        MIXED = 'mixed', 'Mixed'

    class EventFormat(models.TextChoices):
        SINGLES = 'singles', 'Singles'
        DOUBLES = 'doubles', 'Doubles'
        TEAM = 'team', 'Team'
        INDIVIDUAL_RACE = 'individual_race', 'Individual Race'

    season = models.ForeignKey(
        Season,
        on_delete=models.CASCADE,
        related_name='categories',
    )
    sport = models.ForeignKey(
        Sport,
        on_delete=models.CASCADE,
        related_name='categories',
    )
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110, blank=True)
    age_group = models.CharField(
        max_length=20,
        choices=AgeGroup.choices,
        default=AgeGroup.OPEN,
    )
    gender = models.CharField(
        max_length=12,
        choices=GenderDivision.choices,
        default=GenderDivision.OPEN,
    )
    event_format = models.CharField(
        max_length=20,
        choices=EventFormat.choices,
        default=EventFormat.SINGLES,
    )
    distance_label = models.CharField(
        max_length=30,
        blank=True,
        help_text='Optional badge text such as "2 KM", "3 KM", or "5 KM".',
    )
    scheduled_start_time = models.TimeField(null=True, blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['display_order', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['season', 'sport', 'slug'],
                name='uniq_category_per_season_sport',
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f'{self.sport.name} · {self.name} ({self.season.name})'


class Competitor(models.Model):
    """Registered side in a category: 1 player, 2 doubles partners, or a squad."""

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='competitors',
    )
    name = models.CharField(
        max_length=180,
        blank=True,
        help_text='Team name (for Football/Cricket) or auto-filled player name(s).',
    )
    players = models.ManyToManyField(
        'players.Player',
        blank=True,
        related_name='competitor_entries',
    )
    group_name = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['group_name', 'name']

    @property
    def display_name(self) -> str:
        if self.name:
            return self.name
        return ', '.join(p.full_name for p in self.players.all()) or f'Entry #{self.pk}'

    def __str__(self) -> str:
        return f'{self.display_name} ({self.category.name})'


class Match(models.Model):
    """Scheduled, live, completed, rescheduled, or cancelled match."""

    class Stage(models.TextChoices):
        GROUP = 'group', 'Group Stage'
        ROUND_OF_16 = 'r16', 'Round of 16'
        QUARTER_FINAL = 'qf', 'Quarter Final'
        SEMI_FINAL = 'sf', 'Semi Final'
        THIRD_PLACE = 'third_place', '3rd Place'
        FINAL = 'final', 'Final'
        ALLSTAR = 'allstar', 'All-Star / Exhibition'

    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', 'Scheduled'
        LIVE = 'live', 'Live'
        COMPLETED = 'completed', 'Completed'
        WALKOVER = 'walkover', 'Walkover'
        RESCHEDULED = 'rescheduled', 'Rescheduled'
        CANCELLED = 'cancelled', 'Cancelled'

    class WinnerSide(models.IntegerChoices):
        DRAW = 0, 'Draw / Tie'
        SIDE_1 = 1, 'Side 1'
        SIDE_2 = 2, 'Side 2'

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='matches',
    )
    match_code = models.CharField(max_length=20, blank=True)
    stage = models.CharField(
        max_length=20,
        choices=Stage.choices,
        default=Stage.GROUP,
    )
    group_name = models.CharField(max_length=50, blank=True)
    venue = models.CharField(max_length=80, blank=True)
    scheduled_at = models.DateTimeField(null=True, blank=True, db_index=True)

    side1 = models.ForeignKey(
        Competitor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='matches_as_side1',
    )
    side1_label = models.CharField(
        max_length=80,
        blank=True,
        help_text='Seed or knockout slot badge (e.g., "Finalist 1", "Group A #1").',
    )
    side2 = models.ForeignKey(
        Competitor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='matches_as_side2',
    )
    side2_label = models.CharField(
        max_length=80,
        blank=True,
        help_text='Seed or knockout slot badge (e.g., "Finalist 2", "Group B #1").',
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
        db_index=True,
    )
    status_reason = models.CharField(
        max_length=255,
        blank=True,
        help_text='Optional public note for rescheduled, cancelled, or walkover matches.',
    )
    winner_side = models.PositiveSmallIntegerField(
        choices=WinnerSide.choices,
        null=True,
        blank=True,
    )
    score_summary = models.CharField(max_length=120, blank=True)
    score_data = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Matches'
        ordering = ['scheduled_at', 'match_code', 'pk']

    def __str__(self) -> str:
        s1 = self.side1.display_name if self.side1 else (self.side1_label or 'TBD')
        s2 = self.side2.display_name if self.side2 else (self.side2_label or 'TBD')
        prefix = f'[{self.match_code}] ' if self.match_code else ''
        return f'{prefix}{s1} vs {s2}'


class MatchChangeLog(models.Model):
    """Immutable audit trail for coordinator and admin match updates."""

    match = models.ForeignKey(
        Match,
        on_delete=models.CASCADE,
        related_name='change_logs',
    )
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=40)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'{self.action} on {self.match} at {self.created_at:%Y-%m-%d %H:%M}'


class MarathonEntry(models.Model):
    """Marathon registration and race-day timing record."""

    class Status(models.TextChoices):
        REGISTERED = 'registered', 'Registered'
        FINISHED = 'finished', 'Finished'
        DNS = 'dns', 'Did Not Start'
        DNF = 'dnf', 'Did Not Finish'

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='marathon_entries',
    )
    player = models.ForeignKey(
        'players.Player',
        on_delete=models.CASCADE,
        related_name='marathon_entries',
    )
    bib_number = models.CharField(max_length=20, blank=True)
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.REGISTERED,
    )
    start_time = models.TimeField(null=True, blank=True)
    finish_time = models.DurationField(null=True, blank=True)
    rank = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Marathon entries'
        ordering = ['category__display_order', 'player__reported_age', 'player__full_name']
        constraints = [
            models.UniqueConstraint(
                fields=['category', 'player'],
                name='uniq_marathon_entry_per_category_player',
            ),
        ]

    def __str__(self) -> str:
        bib = f'#{self.bib_number} ' if self.bib_number else ''
        return f'{bib}{self.player.full_name} ({self.category.name})'

