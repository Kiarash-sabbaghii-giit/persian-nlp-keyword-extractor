from django.db import models
from django.contrib.auth.models import User


class ExtractionHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='extractions')
    original_filename = models.CharField(max_length=255, blank=True, null=True)
    input_text = models.TextField()
    keywords_json = models.JSONField(default=list)
    top_n = models.IntegerField(default=10)
    threshold = models.FloatField(default=0.5)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"