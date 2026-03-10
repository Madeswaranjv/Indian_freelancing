from django.contrib import admin
from .models import (
    UserProfile, Skill, Category, Job, JobAttachment,
    Proposal, Conversation, Message,FreelancerProfile, PortfolioItem, WorkSubmission, Review, Tip
)

admin.site.register(UserProfile)
admin.site.register(Skill)
admin.site.register(Category)
admin.site.register(Job)
admin.site.register(JobAttachment)
admin.site.register(Proposal)
admin.site.register(Conversation)
admin.site.register(Message)
from .models import WorkSubmission, Review, Tip, FreelancerProfile

admin.site.register(WorkSubmission)
admin.site.register(Review)
admin.site.register(Tip)
# freelancer profile maybe already registered — avoid duplicate registration
try:
    admin.site.register(FreelancerProfile)
except Exception:
    pass
