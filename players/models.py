"""Player profile and privacy models."""

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower
from django.utils.text import slugify


class Player(models.Model):
    """Canonical participant record shared across sports and seasons."""

    class Gender(models.TextChoices):
        MALE = 'M', 'Male'
        FEMALE = 'F', 'Female'
        OTHER = 'O', 'Other'

    full_name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='player_profile',
    )
    gender = models.CharField(max_length=1, choices=Gender.choices, blank=True)

    # Private contact & demographic metadata (never exposed publicly)
    contact_email = models.EmailField(blank=True, db_index=True)
    phone = models.CharField(max_length=20, blank=True)
    guardian_name = models.CharField(max_length=150, blank=True)
    reported_age = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )
    age_reference_date = models.DateField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)

    # Privacy controls
    is_minor = models.BooleanField(default=False)
    is_public_profile = models.BooleanField(default=True)
    bio = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['full_name']
        constraints = [
            models.UniqueConstraint(
                Lower('full_name'),
                Lower('contact_email'),
                condition=~models.Q(contact_email=''),
                name='uniq_player_name_email',
            ),
        ]

    def save(self, *args, **kwargs):
        self.full_name = ' '.join(self.full_name.split())
        self.contact_email = self.contact_email.strip().lower()

        if self.is_minor:
            self.is_public_profile = False

        if not self.slug:
            base_slug = slugify(self.full_name) or 'player'
            candidate = base_slug
            suffix = 2
            while Player.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f'{base_slug}-{suffix}'
                suffix += 1
            self.slug = candidate

        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.full_name

