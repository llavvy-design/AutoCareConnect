from django.db import models


class ContactEnquiry(models.Model):
    full_name = models.CharField(max_length=120)
    email = models.EmailField(max_length=254)
    phone_number = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=160)
    message = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} — {self.full_name}"
