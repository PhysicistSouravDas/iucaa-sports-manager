from django.contrib import admin
from .models import (
    Player,
    Sport,
    BadmintonMatch,
    TableTennisMatch,
    ChessMatch,
    CarromMatch,
    CricketTeam,
    CricketMatch,
    MarathonParticipant,
    MarathonEvent,
    SportCoordinator,
)


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ['player_id', 'name', 'get_sports', 'email']
    list_filter = ['sports']
    search_fields = ['player_id', 'name', 'email']
    ordering = ['name']
    filter_horizontal = ['sports']

    def get_sports(self, obj):
        return ', '.join([s.code for s in obj.sports.all()])
    get_sports.short_description = 'Sports'


@admin.register(Sport)
class SportAdmin(admin.ModelAdmin):
    list_display = ['code', 'name']
    ordering = ['code']


@admin.register(BadmintonMatch)
class BadmintonMatchAdmin(admin.ModelAdmin):
    list_display = ['match_id', 'category', 'group', 'scheduled_date', 'scheduled_time', 'status', 'get_players', 'message']
    list_filter = ['category', 'group', 'status', 'round', 'scheduled_date']
    search_fields = ['match_id', 'player1_name', 'player2_name', 'message']
    ordering = ['scheduled_date', 'scheduled_time']
    date_hierarchy = 'scheduled_date'

    fieldsets = (
        ('Match Info', {
            'fields': ('match_id', 'category', 'round', 'status')
        }),
        ('Schedule', {
            'fields': ('scheduled_date', 'scheduled_time', 'venue')
        }),
        ('Player/Team 1', {
            'fields': ('player1_a', 'player1_b', 'player1_name')
        }),
        ('Player/Team 2', {
            'fields': ('player2_a', 'player2_b', 'player2_name')
        }),
        ('Result', {
            'fields': ('score', 'winner', 'winner_name', 'message')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )

    def get_players(self, obj):
        return f'{obj.get_player1_display()} vs {obj.get_player2_display()}'
    get_players.short_description = 'Players'


@admin.register(TableTennisMatch)
class TableTennisMatchAdmin(admin.ModelAdmin):
    list_display = ['match_id', 'category', 'group', 'round', 'scheduled_date', 'scheduled_time', 'status', 'get_players', 'message']
    list_filter = ['category', 'group', 'round', 'status', 'scheduled_date']
    search_fields = ['match_id', 'player1_name', 'player2_name']
    ordering = ['scheduled_date', 'scheduled_time']

    fieldsets = (
        ('Match Info', {
            'fields': ('match_id', 'category', 'group', 'round', 'status')
        }),
        ('Schedule', {
            'fields': ('scheduled_date', 'scheduled_time', 'venue')
        }),
        ('Players', {
            'fields': ('player1_a', 'player1_b', 'player1_name', 'player2_a', 'player2_b', 'player2_name')
        }),
        ('Result', {
            'fields': ('score', 'winner', 'winner_name', 'message')
        }),
        ('Notes', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
    )

    # define the helper method to show names
    def get_players(self, obj):
        # logic to handle Linked Player object OR Text fallback
        p1 = obj.player1_a.name if obj.player1_a else obj.player1_name or 'TBD'
        # check for doubles partner just in case, though we don't have doubles in our model
        if obj.player1_b:
            p1 += f" & {obj.player1_b.name}"

        p2 = obj.player2_a.name if obj.player2_a else obj.player2_name or 'TBD'
        if obj.player2_b:
            p2 += f" & {obj.player2_b.name}"

        return f'{p1} vs {p2}'

    get_players.short_description = 'Players'

@admin.register(CarromMatch)
class CarromMatchAdmin(admin.ModelAdmin):
    list_display = ['match_id', 'board_number', 'group', 'round', 'scheduled_date', 'scheduled_time', 'status', 'get_players', 'message']
    list_filter = ['group', 'round', 'status', 'scheduled_date', 'board_number']
    search_fields = ['match_id', 'player1_name', 'player2_name']
    ordering = ['scheduled_date', 'scheduled_time', 'board_number']

    fieldsets = (
        ('Match Info', {
            'fields': ('match_id', 'board_number', 'group', 'round', 'status')
        }),
        ('Schedule', {
            'fields': ('scheduled_date', 'scheduled_time')
        }),
        ('Players', {
            'fields': ('player1', 'player1_name', 'player2', 'player2_name')
        }),
        ('Result', {
            'fields': ('winner', 'winner_name', 'message')
        }),
    )

    def get_players(self, obj):
        p1 = obj.player1.name if obj.player1 else obj.player1_name or 'TBD'
        p2 = obj.player2.name if obj.player2 else obj.player2_name or 'TBD'
        return f'{p1} vs {p2}'
    get_players.short_description = 'Players'

@admin.register(ChessMatch)
class ChessMatchAdmin(admin.ModelAdmin):
    list_display = ['match_id', 'category', 'scheduled_date', 'scheduled_time', 'status', 'result']
    list_filter = ['category', 'status', 'round', 'scheduled_date']
    search_fields = ['match_id', 'player1_name', 'player2_name']
    ordering = ['scheduled_date', 'scheduled_time']


@admin.register(CricketTeam)
class CricketTeamAdmin(admin.ModelAdmin):
    list_display = ['team_id', 'name', 'captain']
    search_fields = ['team_id', 'name']
    filter_horizontal = ['players']


@admin.register(CricketMatch)
class CricketMatchAdmin(admin.ModelAdmin):
    list_display = ['match_id', 'get_teams', 'scheduled_date', 'status', 'result']
    list_filter = ['status', 'scheduled_date']
    search_fields = ['match_id', 'team1_name', 'team2_name']
    ordering = ['scheduled_date', 'scheduled_time']

    def get_teams(self, obj):
        t1 = obj.team1.name if obj.team1 else obj.team1_name or 'TBD'
        t2 = obj.team2.name if obj.team2 else obj.team2_name or 'TBD'
        return f'{t1} vs {t2}'
    get_teams.short_description = 'Teams'


@admin.register(MarathonParticipant)
class MarathonParticipantAdmin(admin.ModelAdmin):
    list_display = ['participant_id', 'get_name', 'category', 'status', 'finish_time', 'rank']
    list_filter = ['category', 'status']
    search_fields = ['participant_id', 'name', 'player__name']
    ordering = ['category', 'rank', 'finish_time']

    def get_name(self, obj):
        return obj.player.name if obj.player else obj.name
    get_name.short_description = 'Name'


@admin.register(MarathonEvent)
class MarathonEventAdmin(admin.ModelAdmin):
    list_display = ['event_id', 'name', 'scheduled_date', 'status']
    list_filter = ['status']
    ordering = ['-scheduled_date']

@admin.register(SportCoordinator)
class SportCoordinatorAdmin(admin.ModelAdmin):
    list_display = ['user', 'get_sports']
    filter_horizontal = ['sports']  # makes selecting multiple sports easier

    def get_sports(self, obj):
        return ", ".join([s.name for s in obj.sports.all()])
    get_sports.short_description = 'Assigned Sports'

