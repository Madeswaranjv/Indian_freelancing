#utils.py
from django.db.models import Avg
from .models import Rating, Proposal, Job

def calculate_credibility(freelancer):
    profile = freelancer.freelancer_profile

    # --- Rating Score (45%) ---
    ratings = Rating.objects.filter(freelancer=freelancer)
    if ratings.exists():
        avg_rating = ratings.aggregate(Avg("score"))["score__avg"]
        rating_score = (avg_rating / 5) * 100
    else:
        rating_score = 60  # neutral until rated

    # --- Job Success Score (20%) ---
    jobs = Job.objects.filter(proposals__freelancer=freelancer).distinct()
    completed = jobs.filter(is_open=False).count()
    total_jobs = jobs.count()

    job_success = (completed / total_jobs * 100) if total_jobs else 60

    # --- Proposal Acceptance Score (10%) ---
    proposals = Proposal.objects.filter(freelancer=freelancer)
    accepted = proposals.filter(status="accepted").count()
    sent = proposals.count()

    proposal_score = (accepted / sent * 100) if sent else 50

    # --- Completion Time Score (20%) ---
    # Placeholder (you can refine later)
    completion_score = 70

    # --- Activity Score (5%) ---
    activity_score = 70

    final_score = (
        (rating_score * 0.45)
        + (completion_score * 0.20)
        + (job_success * 0.20)
        + (proposal_score * 0.10)
        + (activity_score * 0.05)
    )

    profile.credibility_score = round(final_score, 2)
    profile.save()

    return profile.credibility_score
