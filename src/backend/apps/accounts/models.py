
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    class Role(models.TextChoices):
        OWNER = 'owner', 'Owner'
        KASIR = 'kasir', 'Kasir'

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.KASIR,
    )

    must_change_password = models.BooleanField(
        default=False
    )

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.OWNER
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
