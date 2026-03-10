#D:\india-freelance\backend\api\urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    JobViewSet,
    ProposalViewSet,
    ConversationViewSet,
    MessageViewSet,
    FreelancerProfileViewSet,
    WorkSubmissionViewSet,
    ReviewViewSet,
    TipViewSet,
    CategoryViewSet,   # ✅ ADD THIS
    register_user,
    login_user,
    get_profile,
    RecommendedJobsAPIView,
    JobTeamViewSet,
)


router = DefaultRouter()

# -----------------------------
# API ROUTES (ViewSets)
# -----------------------------
router.register("jobs", JobViewSet, basename="jobs")
router.register("proposals", ProposalViewSet, basename="proposals")
router.register("conversations", ConversationViewSet, basename="conversations")
router.register("messages", MessageViewSet, basename="messages")
router.register("freelancer-profile", FreelancerProfileViewSet, basename="freelancer-profile")
router.register("submissions", WorkSubmissionViewSet, basename="submissions")
router.register("reviews", ReviewViewSet, basename="reviews")
router.register("tips", TipViewSet, basename="tips")
router.register("team", JobTeamViewSet, basename="team")
router.register("categories", CategoryViewSet, basename="categories")

urlpatterns = [
    # -----------------------------
    # Router-based endpoints
    # -----------------------------
    path("", include(router.urls)),

    # -----------------------------
    # Auth & user
    # -----------------------------
    path("register/", register_user),
    path("login_user/", login_user),
    path("profile/", get_profile),

    # -----------------------------
    # Custom endpoints
    # -----------------------------
    path(
        "recommendations/jobs/",
        RecommendedJobsAPIView.as_view({"get": "list"}),
        name="recommended-jobs"
    ),
]
