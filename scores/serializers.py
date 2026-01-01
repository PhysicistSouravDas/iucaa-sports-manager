"""
DRF Serializers for sports scores.
"""
from rest_framework import serializers
from .models import (
    Player,
    Sport,
    BadmintonMatch,
    TableTennisMatch,
    ChessMatch,
    CarromMatch,     # Added
    CricketTeam,
    CricketMatch,
    MarathonParticipant,
    MarathonEvent,
)


class PlayerSerializer(serializers.ModelSerializer):
    sports = serializers.SlugRelatedField(many=True, slug_field='code', queryset=Sport.objects.all())

    class Meta:
        model = Player
        fields = ['id', 'player_id', 'name', 'sports', 'email', 'phone', 'created_at']


class BadmintonMatchSerializer(serializers.ModelSerializer):
    player1_display = serializers.SerializerMethodField()
    player2_display = serializers.SerializerMethodField()
    winner_display = serializers.SerializerMethodField()
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    group_display = serializers.CharField(source='get_group_display', read_only=True) # Useful for API

    class Meta:
        model = BadmintonMatch
        fields = '__all__'

    def get_player1_display(self, obj):
        return obj.get_player1_display()

    def get_player2_display(self, obj):
        return obj.get_player2_display()

    def get_winner_display(self, obj):
        if obj.winner:
            return obj.winner.name
        return obj.winner_name or ''


class TableTennisMatchSerializer(serializers.ModelSerializer):
    player1_display = serializers.SerializerMethodField()
    player2_display = serializers.SerializerMethodField()
    winner_display = serializers.SerializerMethodField()
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    group_display = serializers.CharField(source='get_group_display', read_only=True)

    class Meta:
        model = TableTennisMatch
        fields = '__all__'

    def get_player1_display(self, obj):
        if obj.player1_a:
            if obj.player1_b:
                return f'{obj.player1_a.name}, {obj.player1_b.name}'
            return obj.player1_a.name
        return obj.player1_name or 'TBD'

    def get_player2_display(self, obj):
        if obj.player2_a:
            if obj.player2_b:
                return f'{obj.player2_a.name}, {obj.player2_b.name}'
            return obj.player2_a.name
        return obj.player2_name or 'TBD'

    def get_winner_display(self, obj):
        if obj.winner:
            return obj.winner.name
        return obj.winner_name or ''


class CarromMatchSerializer(serializers.ModelSerializer):
    """Serializer for the new Carrom model."""
    player1_display = serializers.SerializerMethodField()
    player2_display = serializers.SerializerMethodField()
    winner_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    group_display = serializers.CharField(source='get_group_display', read_only=True)

    class Meta:
        model = CarromMatch
        fields = '__all__'

    def get_player1_display(self, obj):
        if obj.player1:
            return obj.player1.name
        return obj.player1_name or 'TBD'

    def get_player2_display(self, obj):
        if obj.player2:
            return obj.player2.name
        return obj.player2_name or 'TBD'

    def get_winner_display(self, obj):
        if obj.winner:
            return obj.winner.name
        return obj.winner_name or ''


class ChessMatchSerializer(serializers.ModelSerializer):
    player1_display = serializers.SerializerMethodField()
    player2_display = serializers.SerializerMethodField()
    winner_display = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ChessMatch
        fields = '__all__'

    def get_player1_display(self, obj):
        if obj.player1:
            return obj.player1.name
        return obj.player1_name or 'TBD'

    def get_player2_display(self, obj):
        if obj.player2:
            return obj.player2.name
        return obj.player2_name or 'TBD'

    def get_winner_display(self, obj):
        if obj.winner:
            return obj.winner.name
        return obj.winner_name or ''


class CricketTeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = CricketTeam
        fields = '__all__'


class CricketMatchSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    team1_display = serializers.SerializerMethodField()
    team2_display = serializers.SerializerMethodField()

    class Meta:
        model = CricketMatch
        fields = '__all__'

    def get_team1_display(self, obj):
        return obj.team1.name if obj.team1 else obj.team1_name or 'TBD'

    def get_team2_display(self, obj):
        return obj.team2.name if obj.team2 else obj.team2_name or 'TBD'


class MarathonParticipantSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    name_display = serializers.SerializerMethodField()
    finish_time_display = serializers.SerializerMethodField()

    class Meta:
        model = MarathonParticipant
        fields = '__all__'

    def get_name_display(self, obj):
        return obj.player.name if obj.player else obj.name

    def get_finish_time_display(self, obj):
        if obj.finish_time:
            total_seconds = int(obj.finish_time.total_seconds())
            mins, secs = divmod(total_seconds, 60)
            ms = int((obj.finish_time.total_seconds() - total_seconds) * 100)
            return f'{mins}:{secs:02d}.{ms:02d}'
        return ''


class MarathonEventSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = MarathonEvent
        fields = '__all__'

