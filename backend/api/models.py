#models.py
from django.db import models
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from django.utils import timezone

# Postgres-specific fields / indexes (optional; require Postgres extensions)
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField

User = get_user_model()


class UserProfile(models.Model):
    """Attached profile for storing role flags (client / freelancer)."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    is_client = models.BooleanField(default=False)
    is_freelancer = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class Skill(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Category(models.Model):
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name



class FreelancerProfile(models.Model):
    """
    Extra info for freelancers. Keep a credibility_score 0..100 with default 50.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="freelancer_profile")
    title = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    hourly_rate = models.PositiveIntegerField(null=True, blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name="freelancers")
    experience_years = models.PositiveIntegerField(null=True, blank=True)
    education = models.CharField(max_length=255, blank=True)

    # Credibility score used by AI recommendations — default mid-scale so new users aren't penalized.
    credibility_score = models.PositiveIntegerField(default=50)

    def __str__(self):
        return f"{self.user.username} Profile"


class PortfolioItem(models.Model):
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="portfolio_items")
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="portfolio_images/", null=True, blank=True)
    project_link = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.freelancer.username})"


class Job(models.Model):
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    description = models.TextField()
    company = models.CharField(max_length=255, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="jobs")
    skills = models.ManyToManyField(Skill, blank=True, related_name="jobs")
    budget_min = models.PositiveIntegerField(null=True, blank=True)
    budget_max = models.PositiveIntegerField(null=True, blank=True)
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # optional full-text search field (requires postgres extension and maintenance).
    search_vector = SearchVectorField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            GinIndex(fields=["search_vector"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:240]
            candidate = base
            i = 1
            while Job.objects.filter(slug=candidate).exists():
                candidate = f"{base}-{i}"
                i += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} — {self.client}"


class JobAttachment(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to="job_attachments/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attachment for job {self.job_id}"


class Proposal(models.Model):
    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_REJECTED = "rejected"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_REJECTED, "Rejected"),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="proposals")
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="proposals")
    cover_letter = models.TextField()
    amount = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("job", "freelancer")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.freelancer} → {self.job} ({self.status})"


class Conversation(models.Model):
    participants = models.ManyToManyField(User, related_name="conversations")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_message_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-last_message_at", "-updated_at"]

    def __str__(self):
        usernames = ", ".join(u.username for u in self.participants.all())
        return f"Conversation ({usernames})"

    def save(self, *args, **kwargs):
        if not self.last_message_at:
            self.last_message_at = self.updated_at or timezone.now()
        super().save(*args, **kwargs)


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    text = models.TextField(blank=True)
    attachment = models.FileField(upload_to="message_attachments/", null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"Msg {self.id} by {self.sender} @ {self.created_at}"


# -------------------------
# Work / review / tip models
# -------------------------
class WorkSubmission(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="submissions")
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="work_submissions")
    message = models.TextField(blank=True)
    file = models.FileField(upload_to="work_submissions/", null=True, blank=True)
    link = models.URLField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    is_approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]

    def approve(self):
        self.is_approved = True
        self.approved_at = timezone.now()
        self.save(update_fields=["is_approved", "approved_at"])

    def __str__(self):
        return f"Submission {self.id} for {self.job} by {self.freelancer}"


class Review(models.Model):
    """
    Client review of a freelancer for a job: rating 1..5
    The client (reviewer) should be the job.client — enforce at serializer / view level.
    """
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="given_reviews")
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews_received")
    rating = models.PositiveSmallIntegerField()  # 1..5
    text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        from django.core.exceptions import ValidationError
        if not (1 <= self.rating <= 5):
            raise ValidationError("rating must be between 1 and 5")

    def __str__(self):
        return f"Review {self.rating} for {self.freelancer} by {self.reviewer}"


class Tip(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="tips")
    from_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tips_sent")
    to_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tips_received")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Tip {self.amount} from {self.from_user} to {self.to_user}"
class JobTeamMember(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="team_members")
    freelancer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="team_jobs")
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("job", "freelancer")
        ordering = ["-added_at"]

    def __str__(self):
        return f"{self.freelancer.username} in {self.job.title}"
