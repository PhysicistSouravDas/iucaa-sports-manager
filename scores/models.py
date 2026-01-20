"""
Models for IUCAA Sports Portal.
- Player: unique ID per player
- Match: scheduled matches with status (scheduled/completed/cancelled)
- Results stored on Match model after completion
"""
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


class Sport(models.Model):
    """Simple Sport model to allow players to participate in multiple sports."""
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code}: {self.name}'


class Player(models.Model):
    """
    Player database with unique ID.
    ID format: <SPORT_CODE>-<CATEGORY_CODE>-<NUMBER>
    e.g., BAD-MS-001 (Badminton Men's Singles #1)
    """
    player_id = models.CharField(
        max_length=20,
        unique=True,
        help_text='Unique ID: e.g., BAD-MS-001'
    )
    name = models.CharField(max_length=120)
    # A player may participate in one or more sports
    sports = models.ManyToManyField(Sport, related_name='players', blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.player_id}: {self.name}'


class BadmintonMatch(models.Model):
    """
    Badminton match with schedule and result.
    Supports singles, doubles, mixed for men/women/child.
    """
    CATEGORY_CHOICES = [
        ('MS', 'Men Singles'),
        ('WS', 'Women Singles'),
        ('MD', 'Men Doubles'),
        ('WD', 'Women Doubles'),
        ('XD', 'Mixed Doubles'),
        ('BS', 'Boys Singles'),
        ('GS', 'Girls Singles'),
        ('VS', 'Veterans Singles'),
        # Allstar categories
        ('JA', 'Junior Allstar'),
        ('SA', 'Senior Allstar'),
    ]

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('postponed', 'Postponed'),
        ('walkover', 'Walkover'),
    ]

    ROUND_CHOICES = [
        ('league', 'League'),
        ('quarter', 'Quarter Final'),
        ('semi', 'Semi Final'),
        ('final', 'Final'),
    ]

    GROUP_CHOICES = [
        ('A', 'Group A'),
        ('B', 'Group B'),
        ('RR', 'Round Robin'),
    ]

    group = models.CharField(
        max_length=5,
        choices=GROUP_CHOICES,
        blank=True,
        null=True,
        help_text="Leave blank for Knockout stages (Semis/Finals)"
    )

    # Unique match ID: BAD-MS-001
    match_id = models.CharField(
        max_length=20,
        unique=True,
        help_text='Unique ID: e.g., BAD-MS-001'
    )
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES)
    round = models.CharField(max_length=10, choices=ROUND_CHOICES, default='league')

    # Schedule
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    venue = models.CharField(max_length=100, default='IUCAA Sports Complex')

    # Players (for singles: only player1_a and player2_a; for doubles: all four)
    player1_a = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='badminton_p1a', verbose_name='Player/Team 1 (A)'
    )
    player1_b = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='badminton_p1b', verbose_name='Player/Team 1 (B) - Doubles'
    )
    player2_a = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='badminton_p2a', verbose_name='Player/Team 2 (A)'
    )
    player2_b = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='badminton_p2b', verbose_name='Player/Team 2 (B) - Doubles'
    )

    # For TBD matches (semi-finals, finals)
    player1_name = models.CharField(max_length=120, blank=True, help_text='Manual name if player not in DB')
    player2_name = models.CharField(max_length=120, blank=True, help_text='Manual name if player not in DB')

    # Status and result
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')
    score = models.CharField(max_length=60, blank=True, help_text='e.g., 21-18, 21-15')
    winner = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='badminton_wins', verbose_name='Winner'
    )
    winner_name = models.CharField(max_length=120, blank=True, help_text='Winner name for display')

    message = models.CharField(max_length=255, blank=True, help_text="Public note e.g. 'Walkover by Sourav', 'Court Maintenance'")
    notes = models.TextField(blank=True) # Internal notes
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_date', 'scheduled_time']
        verbose_name_plural = 'Badminton Matches'

    def __str__(self):
        p1 = self.get_player1_display()
        p2 = self.get_player2_display()
        return f'{self.match_id}: {p1} vs {p2}'

    def get_player1_display(self):
        """Return player 1 name(s) for display."""
        if self.player1_a:
            if self.player1_b:
                return f'{self.player1_a.name}, {self.player1_b.name}'
            return self.player1_a.name
        return self.player1_name or 'TBD'

    def get_player2_display(self):
        """Return player 2 name(s) for display."""
        if self.player2_a:
            if self.player2_b:
                return f'{self.player2_a.name}, {self.player2_b.name}'
            return self.player2_a.name
        return self.player2_name or 'TBD'


class TableTennisMatch(models.Model):
    """Table Tennis match with schedule and result."""
    CATEGORY_CHOICES = [
        ('MS', 'Men Singles'),
        ('WS', 'Women Singles'),
        ('MD', 'Men Doubles'),
        ('WD', 'Women Doubles'),
        ('XD', 'Mixed Doubles'),
    ]

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('postponed', 'Postponed'),
        ('walkover', 'Walkover'),
    ]

    ROUND_CHOICES = [
        ('league', 'League'),
        ('playoff', 'Playoff / Tie-Breaker'),
        ('quarter', 'Quarter Final'),
        ('semi', 'Semi Final'),
        ('final', 'Final'),
        ('third_place', 'Third Place'),
        ('friendly', 'Friendly'),
    ]

    GROUP_CHOICES = [
        ('A', 'Group A'),
        ('B', 'Group B'),
    ]

    round = models.CharField(
        max_length=20,
        choices=ROUND_CHOICES,
        default='league',
    )

    group = models.CharField(
        max_length=5,
        choices=GROUP_CHOICES,
        blank=True,
        null=True,
    )

    match_id = models.CharField(max_length=20, unique=True)
    category = models.CharField(max_length=10, choices=CATEGORY_CHOICES, blank=True, null=True)

    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    venue = models.CharField(max_length=100, default='IUCAA Sports Complex')

    player1_a = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='tt_p1a'
    )
    player1_b = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='tt_p1b'
    )
    player2_a = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='tt_p2a'
    )
    player2_b = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='tt_p2b'
    )
    player1_name = models.CharField(max_length=120, blank=True)
    player2_name = models.CharField(max_length=120, blank=True)

    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')
    score = models.CharField(max_length=60, blank=True)
    winner = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='tt_wins'
    )
    winner_name = models.CharField(max_length=120, blank=True)

    message = models.CharField(max_length=255, blank=True, help_text="Public note e.g. 'Walkover'")

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_date', 'scheduled_time']
        verbose_name_plural = 'Table Tennis Matches'

    def __str__(self):
        return f'{self.match_id}: {self.player1_name or "TBD"} vs {self.player2_name or "TBD"}'

class CarromMatch(models.Model):
    """
    Carrom match with support for Group A-F.
    """
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('postponed', 'Postponed'),
        ('walkover', 'Walkover'),
    ]

    ROUND_CHOICES = [
        ('league', 'League'),
        ('playoff', 'Playoff / Tie-Breaker'),
        ('quarter', 'Quarter Final'),
        ('semi', 'Semi Final'),
        ('final', 'Final'),
        ('third_place', 'Third Place'),
        ('friendly', 'Friendly'),
    ]

    GROUP_CHOICES = [
        ('A', 'Group A'),
        ('B', 'Group B'),
        ('C', 'Group C'),
        ('D', 'Group D'),
        ('E', 'Group E'),
        ('F', 'Group F'),
    ]

    round = models.CharField(
        max_length=20,
        choices=ROUND_CHOICES,
        default='league',
    )

    match_id = models.CharField(max_length=20, unique=True)
    
    # Carrom Schedule
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    
    # Specific to your HTML view: Board Number
    board_number = models.PositiveIntegerField(default=1, help_text="e.g. Board 1 or Board 2")

    # Group logic
    group = models.CharField(
        max_length=5, 
        choices=GROUP_CHOICES, 
        blank=True, 
        null=True
    )

    # Players (Singles Only usually, but let's allow text for Doubles if needed)
    player1 = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='carrom_p1'
    )
    player2 = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='carrom_p2'
    )
    player1_name = models.CharField(max_length=120, blank=True)
    player2_name = models.CharField(max_length=120, blank=True)

    # Results
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')
    score = models.CharField(max_length=60, blank=True, help_text="Format: Points-Margin (e.g., 2-15)")
    winner = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='carrom_wins'
    )
    winner_name = models.CharField(max_length=120, blank=True)

    message = models.CharField(max_length=255, blank=True, help_text="Public note e.g. 'Walkover'")

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_date', 'scheduled_time']
        verbose_name_plural = 'Carrom Matches'

    def __str__(self):
        p1 = self.player1.name if self.player1 else self.player1_name or 'TBD'
        p2 = self.player2.name if self.player2 else self.player2_name or 'TBD'
        return f'{self.match_id}: {p1} vs {p2} (Board {self.board_number})'


class ChessMatch(models.Model):
    """Chess tournament match."""
    CATEGORY_CHOICES = [
        ('terrific tauris', 'Terrific Tauris'),
        ('amazing alpha centauris', 'Amazing Alpha Centauris'),
    ]

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('postponed', 'Postponed'),
    ]

    ROUND_CHOICES = [
        ('league', 'League'),
        ('quarter', 'Quarter Final'),
        ('semi', 'Semi Final'),
        ('final', 'Final'),
    ]

    match_id = models.CharField(max_length=20, unique=True)
    category = models.CharField(max_length=80, choices=CATEGORY_CHOICES, null=True)
    round = models.CharField(max_length=10, choices=ROUND_CHOICES, default='league')
    # TODO: round is also a keyword in python3, so consider changing this in future

    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    venue = models.CharField(max_length=100, default='IUCAA Sports Complex')

    player1 = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='chess_p1'
    )
    player2 = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='chess_p2'
    )
    player1_name = models.CharField(max_length=120, blank=True)
    player2_name = models.CharField(max_length=120, blank=True)

    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')
    result = models.CharField(max_length=10, blank=True, help_text='1-0, 0-1, or 0.5-0.5')
    winner = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='chess_wins'
    )
    winner_name = models.CharField(max_length=120, blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_date', 'scheduled_time']
        verbose_name_plural = 'Chess Matches'

    def __str__(self):
        p1 = self.player1.name if self.player1 else self.player1_name or 'TBD'
        p2 = self.player2.name if self.player2 else self.player2_name or 'TBD'
        return f'{self.match_id}: {p1} vs {p2}'


class CricketTeam(models.Model):
    """Cricket team with unique ID."""
    team_id = models.CharField(max_length=20, unique=True, help_text='e.g., CRI-TEAM-001')
    name = models.CharField(max_length=120)
    captain = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='cricket_captain'
    )
    players = models.ManyToManyField(Player, related_name='cricket_teams', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.team_id}: {self.name}'


class CricketMatch(models.Model):
    """Cricket match with schedule and scorecard."""
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('postponed', 'Postponed'),
    ]

    match_id = models.CharField(max_length=20, unique=True)

    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    venue = models.CharField(max_length=100, default='IUCAA Sports Complex')

    team1 = models.ForeignKey(
        CricketTeam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='cricket_team1'
    )
    team2 = models.ForeignKey(
        CricketTeam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='cricket_team2'
    )
    team1_name = models.CharField(max_length=120, blank=True)
    team2_name = models.CharField(max_length=120, blank=True)

    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')

    # Scores
    team1_runs = models.PositiveIntegerField(default=0)
    team1_wickets = models.PositiveIntegerField(default=0)
    team1_overs = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    team2_runs = models.PositiveIntegerField(default=0)
    team2_wickets = models.PositiveIntegerField(default=0)
    team2_overs = models.DecimalField(max_digits=4, decimal_places=1, default=0)

    winner = models.ForeignKey(
        CricketTeam, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='cricket_wins'
    )
    result = models.CharField(max_length=200, blank=True, help_text='e.g., Team A won by 20 runs')

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_date', 'scheduled_time']
        verbose_name_plural = 'Cricket Matches'

    def __str__(self):
        t1 = self.team1.name if self.team1 else self.team1_name or 'TBD'
        t2 = self.team2.name if self.team2 else self.team2_name or 'TBD'
        return f'{self.match_id}: {t1} vs {t2}'


class MarathonParticipant(models.Model):
    """Marathon participant with registration and result."""
    # CATEGORY_CHOICES = [
    #     ('FUN', 'Fun Run'),
    #     ('JUN', 'Junior Run'),
    #     ('YTH', 'Youth Run'),
    #     ('OPN', 'Open Run'),
    #     ('VET', 'Veteran Run'),
    #     ('GLD', 'Golden Year Run'),
    # ]

    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
    ]

    STATUS_CHOICES = [
        ('registered', 'Registered'),
        ('not_registered', 'Not Registered'),
        ('started', 'Started'),
        ('finished', 'Finished'),
        ('dnf', 'Did Not Finish'),
        ('dns', 'Did Not Start'),
    ]

    participant_id = models.CharField(max_length=20, unique=True, help_text='e.g., MAR-FUN-001')
    player = models.ForeignKey(
        Player, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='marathon_entries'
    )
    name = models.CharField(max_length=120, blank=True, help_text='Name if not in player DB')
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, default='M')
    # category = models.CharField(max_length=3, choices=CATEGORY_CHOICES)
    category = models.CharField(max_length=100)

    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='registered')

    # new added fields for specific timing
    start_time = models.TimeField(null=True, blank=True, help_text="Race Start Time (e.g. 07:15:00)")
    finish_clock_time = models.TimeField(null=True, blank=True, help_text="Actual Finish Time (e.g. 07:45:42)")

    # below's finish time is basically finish_clock_time - start_time, but not calculated from those
    finish_time = models.DurationField(null=True, blank=True, help_text='HH:MM:SS')
    rank = models.PositiveIntegerField(null=True, blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'rank', 'finish_time']

    def __str__(self):
        pname = self.player.name if self.player else self.name
        return f'{self.participant_id}: {pname} ({self.category})'


class MarathonEvent(models.Model):
    """Marathon event with schedule."""
    event_id = models.CharField(max_length=20, unique=True, help_text='e.g., MAR-2025')
    name = models.CharField(max_length=120, default='IUCAA 5K Marathon')
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    venue = models.CharField(max_length=100, default='IUCAA Campus')

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-scheduled_date']

    def __str__(self):
        return f'{self.event_id}: {self.name} on {self.scheduled_date}'

# SportsCoordinator Model, which links a User to Multiple Sports
class SportCoordinator(models.Model):
    # one user, one profile
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='coordinator_profile')

    # one profile can manage many sports
    sports = models.ManyToManyField(Sport, related_name='coordinators', blank=True)

    def __str__(self):
        sport_names = ", ".join([s.code for s in self.sports.all()])
        return f"{self.user.username} [{sport_names}]"

