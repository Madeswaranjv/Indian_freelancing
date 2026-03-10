# api/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Review, WorkSubmission, FreelancerProfile

@receiver(post_save, sender=Review)
def update_freelancer_credibility(sender, instance, created, **kwargs):
    if not created:
        return
    from django.db.models import Avg, Count
    freelancer = instance.freelancer
    fp, _ = FreelancerProfile.objects.get_or_create(user=freelancer)
    agg = Review.objects.filter(freelancer=freelancer).aggregate(avg_rating=Avg("rating"), count=Count("id"))
    avg_rating = agg["avg_rating"] or 0
    count = agg["count"] or 0
    # map 1..5 -> 0..100
    rating_score = ((avg_rating - 1) / 4.0) * 100 if avg_rating else 50
    # small completion bonus if an approved submission exists for this job
    submissions = WorkSubmission.objects.filter(job=instance.job, freelancer=freelancer, is_approved=True)
    time_bonus = 0
    if submissions.exists():
        s = submissions.order_by("submitted_at").first()
        delta_days = (s.submitted_at - instance.job.created_at).days if instance.job.created_at else 0
        if delta_days < 3:
            time_bonus = 8
        elif delta_days < 7:
            time_bonus = 5
    review_factor = min(count, 20) / 20.0
    baseline = getattr(fp, "credibility_score", 50) or 50
    new_score = (baseline * 0.25) + (rating_score * (0.6 * (0.5 + review_factor/2))) + (time_bonus * 0.15)
    new_score = max(0, min(100, int(round(new_score))))
    fp.credibility_score = new_score
    fp.save(update_fields=["credibility_score"])
