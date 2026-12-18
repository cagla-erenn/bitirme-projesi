from django.conf import settings
from django.db import models


class MutationReceipt(models.Model):
    """A committed API mutation may be retried without creating a second record."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    key = models.CharField(max_length=80)
    fingerprint = models.CharField(max_length=64)
    response = models.JSONField(default=dict)
    response_status = models.PositiveSmallIntegerField(default=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['actor', 'key'], name='unique_actor_mutation_key')]
