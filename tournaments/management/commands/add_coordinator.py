"""Create or link a sport coordinator account tied to an existing Player."""

import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from players.models import Player
from tournaments.models import Sport

User = get_user_model()

WORDS_A = (
    'Aurora', 'Comet', 'Cosmos', 'Eclipse', 'Galaxy', 'Helios',
    'Kepler', 'Lunar', 'Meteor', 'Nebula', 'Nova', 'Orbit',
    'Orion', 'Photon', 'Planet', 'Pulsar', 'Quasar', 'Saturn',
    'Sirius', 'Solar', 'Stellar', 'Transit', 'Vega', 'Zenith',
)

WORDS_B = (
    'Amber', 'Cedar', 'Cloud', 'Coral', 'Crest', 'Delta',
    'Ember', 'Falcon', 'Flint', 'Forest', 'Frost', 'Harbor',
    'Maple', 'Meadow', 'Pebble', 'Quartz', 'River', 'Shadow',
    'Silver', 'Spark', 'Summit', 'Timber', 'Valley', 'Willow',
)


def generate_passphrase() -> str:
    """Return a memorable, cryptographically random passphrase (e.g. Pulsar-Maple-47)."""
    w1 = secrets.choice(WORDS_A)
    w2 = secrets.choice(WORDS_B)
    num = secrets.randbelow(88) + 11  # 11..98
    return f'{w1}-{w2}-{num}'


def resolve_player(name_query: str) -> Player:
    """Find an existing Player by exact name first, then unique partial match."""
    cleaned = ' '.join(name_query.split())
    exact = Player.objects.filter(full_name__iexact=cleaned).first()
    if exact is not None:
        return exact

    matches = list(Player.objects.filter(full_name__icontains=cleaned)[:5])
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ', '.join(p.full_name for p in matches)
        raise CommandError(f'Ambiguous player name "{name_query}". Matches: {names}')
    raise CommandError(
        f'No Player found matching "{name_query}". '
        'Pass --non-player to create a coordinator who is not in the Player table.'
    )


def resolve_sport(sport_query: str) -> Sport:
    """Find a Sport by slug or case-insensitive name."""
    cleaned = sport_query.strip()
    sport = Sport.objects.filter(slug__iexact=cleaned).first()
    if sport is None:
        sport = Sport.objects.filter(name__iexact=cleaned).first()
    if sport is None:
        available = ', '.join(Sport.objects.values_list('slug', flat=True))
        raise CommandError(f'Sport "{sport_query}" not found. Available slugs: {available}')
    return sport


def make_unique_username(full_name: str) -> str:
    """Derive a clean lowercase username like 'alok.mishra'."""
    base = slugify(full_name).replace('-', '.') or 'coordinator'
    candidate = base[:140]
    suffix = 2
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f'{base[:135]}{suffix}'
        suffix += 1
    return candidate


class Command(BaseCommand):
    help = 'Create or link a non-staff Coordinator user for one or more sports.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--name',
            required=True,
            help='Player full name (or unique partial name, e.g. "Alok Mishra" or "Sudeb").',
        )
        parser.add_argument(
            '--sport',
            required=True,
            action='append',
            help='Sport slug or name (e.g. badminton, table-tennis, carrom). Repeat for multiple sports.',
        )
        parser.add_argument(
            '--email',
            default='',
            help='Coordinator email (optional if Player already has contact_email).',
        )
        parser.add_argument(
            '--username',
            default='',
            help='Optional custom username (defaults to firstname.lastname).',
        )
        parser.add_argument(
            '--non-player',
            action='store_true',
            help='Allow creating a coordinator who is not registered in the Player table.',
        )
        parser.add_argument(
            '--reset-password',
            action='store_true',
            help='Generate a fresh passphrase if this coordinator already has a user account.',
        )
        parser.add_argument(
            '--send-email',
            action='store_true',
            help='Email login credentials privately to the coordinator.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        sports = [resolve_sport(s) for s in options['sport']]
        player = None if options['non_player'] else resolve_player(options['name'])

        full_name = player.full_name if player else ' '.join(options['name'].split())
        email = (options['email'] or (player.contact_email if player else '')).strip().lower()
        if options['send_email'] and not email:
            raise CommandError('Cannot use --send-email without an email address (--email or player.contact_email).')

        user = player.user if player else None
        generated_password = None
        user_created = False

        if user is None and options['username']:
            user = User.objects.filter(username__iexact=options['username'].strip()).first()

        if user is None:
            username = (options['username'] or make_unique_username(full_name)).strip().lower()
            parts = full_name.split(' ', 1)
            first_name = parts[0][:150]
            last_name = (parts[1] if len(parts) > 1 else '')[:150]
            generated_password = generate_passphrase()

            user = User.objects.create_user(
                username=username,
                email=email,
                password=generated_password,
                first_name=first_name,
                last_name=last_name,
            )
            user.is_staff = False
            user.is_superuser = False
            user.save(update_fields=['is_staff', 'is_superuser'])
            user_created = True
        else:
            if email and not user.email:
                user.email = email
                user.save(update_fields=['email'])
            if options['reset_password']:
                generated_password = generate_passphrase()
                user.set_password(generated_password)
                user.save(update_fields=['password'])

        if player is not None:
            dirty_fields = []
            if player.user_id != user.pk:
                player.user = user
                dirty_fields.append('user')
            if email and not player.contact_email:
                player.contact_email = email
                dirty_fields.append('contact_email')
            if dirty_fields:
                player.save(update_fields=dirty_fields)

        for sp in sports:
            sp.coordinators.add(user)

        sport_names = ', '.join(sp.name for sp in sports)

        if options['send_email']:
            body_lines = [
                f'Hello {full_name},',
                '',
                f'You have been added as a coordinator for {sport_names} on the IASE 2026-27 portal.',
                '',
                'Portal URL: https://iase.iucaa.in/coordinator/',
                f'Username:   {user.username}',
            ]
            if generated_password:
                body_lines.append(f'Password:   {generated_password}')
                body_lines.append('')
                body_lines.append(
                    'You can keep this password or change it anytime after logging in '
                    '(top-right "Change Password" link).'
                )
            else:
                body_lines.append('Password:   (unchanged — use your existing password or click "Set or reset password via email")')
            body_lines.extend([
                '',
                'Note: For transparency and easy troubleshooting, all match updates '
                '(scores, LIVE status, reschedules, and cancellations) are automatically '
                'logged with your account and timestamp. Please do not share your login credentials.',
                '',
                '— IASE 2026-27 Portal',
            ])

            send_mail(
                subject=f'IASE 2026-27 Coordinator Access ({sport_names})',
                message='\n'.join(body_lines),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )

        status_label = 'CREATED' if user_created else 'UPDATED'
        self.stdout.write(self.style.SUCCESS(f'[{status_label}] Coordinator linked successfully:'))
        self.stdout.write(f'  Player   : {player.full_name if player else "(non-player)"}')
        self.stdout.write(f'  Username : {user.username}')
        self.stdout.write(f'  Email    : {user.email or "(none)"}')
        self.stdout.write(f'  Sports   : {sport_names}')
        self.stdout.write(f'  Staff    : {user.is_staff} (Admin blocked: {not user.is_staff})')
        if generated_password:
            self.stdout.write(f'  Password : {generated_password}')
        else:
            self.stdout.write('  Password : (unchanged — pass --reset-password to rotate)')
        if options['send_email']:
            self.stdout.write(self.style.SUCCESS(f'  Welcome email sent to {email}'))

