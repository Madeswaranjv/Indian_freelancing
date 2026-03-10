#backend/api/views.py
from rest_framework import viewsets, filters, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly
)
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.contrib.auth import authenticate, get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count

# MODELS
from .models import (
    Job,
    Proposal,
    Conversation,
    Message,
    FreelancerProfile,
    Skill,
    Category,
    UserProfile,
    WorkSubmission,
    Review,
    Tip,
    JobTeamMember,
)

# SERIALIZERS
from .serializers import (
    RegisterSerializer,
    UserSerializer,
    SkillSerializer,
    CategorySerializer,
    JobListSerializer,
    JobDetailSerializer,
    ProposalSerializer,
    ProposalDetailSerializer,
    FreelancerProfileSerializer,
    MessageSerializer,
    ConversationListSerializer,
    ConversationDetailSerializer,
    WorkSubmissionSerializer,
    ReviewSerializer,
    TipSerializer,
    JobTeamMemberSerializer,
)

# PERMISSIONS
from .permissions import (
    IsClientUser,
    IsFreelancerUser,
    IsOwnerOrReadOnly,
    IsParticipant
)

User = get_user_model()


# =====================================================================
# AUTH
# =====================================================================

@csrf_exempt
@api_view(["POST"])
@permission_classes([AllowAny])
def register_user(request):
    data = request.data

    name = data.get("name") or "User"
    email = data.get("email")
    password = data.get("password")
    role = data.get("role")  # freelancer / client

    if not email or not password:
        return Response({"error": "Email and password required"}, status=400)

    if role not in ["freelancer", "client"]:
        return Response({"error": "Role must be freelancer or client"}, status=400)

    if User.objects.filter(email=email).exists():
        return Response({"error": "Email already exists"}, status=400)

    base = email.split("@")[0]
    username = base
    i = 1
    while User.objects.filter(username=username).exists():
        username = f"{base}{i}"
        i += 1

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
    )

    if role == "freelancer":
        UserProfile.objects.create(user=user, is_freelancer=True)
        FreelancerProfile.objects.create(user=user)
    else:
        UserProfile.objects.create(user=user, is_client=True)

    return Response({"message": "User registered successfully"}, status=201)


@api_view(["POST"])
@permission_classes([AllowAny])
def login_user(request):
    email = request.data.get("email")
    password = request.data.get("password")

    if not email or not password:
        return Response({"error": "Email and password required"}, status=400)

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return Response({"error": "Invalid email or password"}, status=400)

    user = authenticate(username=user.username, password=password)
    if user is None:
        return Response({"error": "Invalid email or password"}, status=400)

    refresh = RefreshToken.for_user(user)

    return Response({
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": UserSerializer(user).data,
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_profile(request):
    return Response(UserSerializer(request.user).data)

# =====================================================================
# CATEGORY VIEWSET
# =====================================================================

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Returns list of all job categories.
    Read-only: used by frontend filters.
    """
    queryset = Category.objects.all().order_by("name")
    serializer_class = CategorySerializer

# =====================================================================
# JOB VIEWSET
# =====================================================================

class JobViewSet(viewsets.ModelViewSet):
    serializer_class = JobDetailSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category__slug", "skills__name", "is_open"]
    search_fields = ["title", "description"]
    ordering_fields = ["created_at", "budget_min", "budget_max"]

    def get_serializer_class(self):
        if self.action == "list":
            return JobListSerializer
        return JobDetailSerializer

    # ------------------------------------------------------------------
    # FILTER / SEARCH QUERYSET (fully working now)
    # ------------------------------------------------------------------
    def get_queryset(self):
        qs = Job.objects.all()

        category_slug = self.request.query_params.get("category__slug")
        skill = self.request.query_params.get("skills__name")
        search = self.request.query_params.get("search")

        if category_slug:
            qs = qs.filter(category__slug=category_slug)

        if skill:
            qs = qs.filter(skills__name__icontains=skill)

        if search:
            qs = qs.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search)
            )

        return qs.select_related("category", "client").prefetch_related("skills")

    # ------------------------------------------------------------------
    # CREATE JOB WITH AUTO-CATEGORY DETECTION
    # ------------------------------------------------------------------
    def perform_create(self, serializer):
        user = self.request.user

        if not (hasattr(user, "profile") and user.profile.is_client):
            raise PermissionDenied("Only clients can post jobs.")

        title = self.request.data.get("title", "").lower()

        CATEGORY_MAP = {
            "web": "Web Development",
            "website": "Web Development",
            "frontend": "Web Development",
            "backend": "Web Development",
            "fullstack": "Web Development",
            "app": "App Development",
            "android": "App Development",
            "ios": "App Development",
            "mobile": "App Development",
            "video": "Editing",
            "edit": "Editing",
            "reel": "Editing",
            "paint": "Painting",
            "drawing": "Painting",
            "design": "Design",
            "logo": "Design",
            "graphics": "Design",
        }

        from django.utils.text import slugify
        category_obj = None

        for keyword, name in CATEGORY_MAP.items():
            if keyword in title:
                category_obj, _ = Category.objects.get_or_create(
                    name=name,
                    defaults={"slug": slugify(name)},
                )
                break

        # Default category
        if category_obj is None:
            category_obj, _ = Category.objects.get_or_create(
                name="Miscellaneous",
                defaults={"slug": "misc"},
            )

        serializer.save(client=user, category=category_obj)

    # ------------------------------------------------------------------
    # UPDATE JOB
    # ------------------------------------------------------------------
    def perform_update(self, serializer):
        if self.request.user != serializer.instance.client:
            raise PermissionDenied("Not owner of job.")
        serializer.save()

    # ------------------------------------------------------------------
    # DELETE JOB
    # ------------------------------------------------------------------
    def perform_destroy(self, instance):
        if self.request.user != instance.client:
            raise PermissionDenied("Not owner of job.")
        instance.delete()






# =====================================================================
# PROPOSALS
# =====================================================================

class ProposalViewSet(viewsets.ModelViewSet):
    queryset = Proposal.objects.select_related("job", "freelancer")
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["job__slug", "status", "freelancer__username"]
    ordering_fields = ["created_at", "amount"]
    ordering = ["-created_at"]

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsFreelancerUser()]
        if self.action in ["accept", "reject"]:
            return [IsAuthenticated()]
        return [IsAuthenticatedOrReadOnly()]

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return ProposalDetailSerializer
        return ProposalSerializer

    def perform_create(self, serializer):
        serializer.save(freelancer=self.request.user)

    # ---------------------
    # ACCEPT PROPOSAL
    # ---------------------
    @action(detail=True, methods=["POST"])
    def accept(self, request, pk=None):
        proposal = self.get_object()

        if proposal.job.client != request.user:
            return Response({"error": "Not allowed"}, status=403)

        proposal.status = "accepted"
        proposal.save()

        # Add to team
        JobTeamMember.objects.get_or_create(
            job=proposal.job,
            freelancer=proposal.freelancer
        )

        # Auto-create chat
        conv = Conversation.objects.filter(
            participants=request.user
        ).filter(participants=proposal.freelancer).first()

        if not conv:
            conv = Conversation.objects.create()
            conv.participants.add(request.user, proposal.freelancer)
            conv.save()

        return Response({"message": "Proposal accepted"})

    # ---------------------
    # REJECT PROPOSAL
    # ---------------------
    @action(detail=True, methods=["POST"])
    def reject(self, request, pk=None):
        proposal = self.get_object()

        if proposal.job.client != request.user:
            return Response({"error": "Not allowed"}, status=403)

        proposal.status = "rejected"
        proposal.save()
        return Response({"message": "Proposal rejected"})


# =====================================================================
# CHAT
# =====================================================================

class ConversationViewSet(viewsets.ModelViewSet):
    queryset = Conversation.objects.all().prefetch_related("participants", "messages")
    permission_classes = [IsAuthenticated]
    ordering = ["-last_message_at"]

    def get_serializer_class(self):
        return ConversationListSerializer if self.action == "list" else ConversationDetailSerializer

    def get_queryset(self):
        return Conversation.objects.filter(participants=self.request.user)

    def create(self, request, *args, **kwargs):
        other_id = request.data.get("participant_id")
        if not other_id:
            return Response({"error": "participant_id required"}, status=400)
        if int(other_id) == request.user.id:
            return Response({"error": "Cannot chat with yourself"}, status=400)

        other = get_object_or_404(User, pk=other_id)

        conv = Conversation.objects.filter(participants=request.user).filter(participants=other).first()
        if conv:
            serializer = ConversationDetailSerializer(conv, context={"request": request})
            return Response(serializer.data)

        conv = Conversation.create()
        conv.participants.add(request.user, other)
        conv.save()

        serializer = ConversationDetailSerializer(conv, context={"request": request})
        return Response(serializer.data, status=201)

    @action(detail=True, methods=["POST"])
    def mark_read(self, request, pk=None):
        conv = self.get_object()
        conv.messages.filter(is_read=False).exclude(sender=request.user).update(is_read=True)
        return Response({"message": "Messages marked as read"})


# =====================================================================
# MESSAGE VIEWSET
# =====================================================================

class MessageViewSet(viewsets.ModelViewSet):
    queryset = Message.objects.select_related("conversation", "sender")
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        conv_id = self.request.query_params.get("conversation")
        user = self.request.user

        if conv_id:
            conv = get_object_or_404(Conversation, pk=conv_id)
            if user not in conv.participants.all():
                return Message.objects.none()
            return Message.objects.filter(conversation=conv)

        return Message.objects.filter(conversation__participants=user)

    def perform_create(self, serializer):
        conv_id = self.request.data.get("conversation")
        if not conv_id:
            raise PermissionDenied("conversation id required")

        conv = get_object_or_404(Conversation, pk=conv_id)

        if self.request.user not in conv.participants.all():
            raise PermissionDenied("Not part of this conversation")

        msg = serializer.save()

        conv.last_message_at = msg.created_at
        conv.save(update_fields=["last_message_at"])

        return msg


# =====================================================================
# FREELANCER PROFILES
# =====================================================================

class FreelancerProfileViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = FreelancerProfileSerializer
    queryset = FreelancerProfile.objects.all()

    def list(self, request):
        qs = FreelancerProfile.objects.filter(user=request.user)
        return Response(self.get_serializer(qs, many=True).data)

    def retrieve(self, request, pk=None):
        profile = get_object_or_404(FreelancerProfile, user_id=pk)
        return Response(self.get_serializer(profile).data)

    def update(self, request, *args, **kwargs):
        profile = FreelancerProfile.objects.filter(user=request.user).first()
        if not profile:
            return Response({"error": "Profile not found"}, status=404)

        ser = self.get_serializer(profile, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)

    def create(self, request, *args, **kwargs):
        if FreelancerProfile.objects.filter(user=request.user).exists():
            return Response({"error": "Profile already exists"}, status=400)

        ser = self.get_serializer(data=request.data)
        ser.is_valid(raise_exception=True)
        ser.save(user=request.user)
        return Response(ser.data, status=201)


# =====================================================================
# RECOMMENDED JOBS
# =====================================================================

class RecommendedJobsAPIView(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        profile = getattr(request.user, "freelancer_profile", None)
        if not profile:
            return Response({"error": "Complete freelancer profile first."}, status=400)

        freelancer_skills = list(profile.skills.values_list("id", flat=True))
        freelancer_rate = profile.hourly_rate or 0
        credibility = (profile.credibility_score or 0) / 100

        jobs = Job.objects.filter(is_open=True).prefetch_related("skills", "category")

        results = []

        for job in jobs:
            job_skill_ids = list(job.skills.values_list("id", flat=True))

            skill_match = (
                len(set(freelancer_skills) & set(job_skill_ids)) / len(job_skill_ids)
                if job_skill_ids else 0
            )

            if job.budget_min and job.budget_max:
                budget_match = 1.0 if job.budget_min <= freelancer_rate <= job.budget_max else 0.0
            else:
                budget_match = 0.5

            category_match = 1 if profile.skills.filter(jobs__category=job.category).exists() else 0

            final_score = (
                skill_match * 50 +
                budget_match * 10 +
                category_match * 10 +
                credibility * 30
            )

            results.append({
                "job": JobListSerializer(job).data,
                "score": round(final_score, 2),
                "skill_match": round(skill_match, 2),
                "budget_match": budget_match,
                "category_match": category_match,
            })

        results = sorted(results, key=lambda x: x["score"], reverse=True)
        return Response(results[:20])


# =====================================================================
# WORK SUBMISSIONS
# =====================================================================

class WorkSubmissionViewSet(viewsets.ModelViewSet):
    queryset = WorkSubmission.objects.select_related("job", "freelancer")
    serializer_class = WorkSubmissionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        profile = getattr(user, "profile", None)

        if profile and profile.is_client:
            return self.queryset.filter(job__client=user)

        return self.queryset.filter(freelancer=user)

    def perform_create(self, serializer):
        profile = getattr(self.request.user, "profile", None)
        if not (profile and profile.is_freelancer):
            raise PermissionDenied("Only freelancers can submit work.")
        serializer.save(freelancer=self.request.user)


# =====================================================================
# REVIEWS
# =====================================================================

class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.select_related("job", "reviewer", "freelancer")
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        freelancer_id = self.request.query_params.get("freelancer")
        if freelancer_id:
            return self.queryset.filter(freelancer__id=freelancer_id)
        return self.queryset.all()


# =====================================================================
# TIPS
# =====================================================================

class TipViewSet(viewsets.ModelViewSet):
    queryset = Tip.objects.select_related("job", "from_user", "to_user")
    serializer_class = TipSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return self.queryset.filter(Q(from_user=user) | Q(to_user=user))

    def perform_create(self, serializer):
        serializer.save(from_user=self.request.user)


# =====================================================================
# TEAM SYSTEM
# =====================================================================

class JobTeamViewSet(viewsets.ModelViewSet):
    queryset = JobTeamMember.objects.select_related("job", "freelancer")
    serializer_class = JobTeamMemberSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return JobTeamMember.objects.filter(job__client=user)

    def create(self, request, *args, **kwargs):
        job_id = request.data.get("job")
        freelancer_id = request.data.get("freelancer")

        job = get_object_or_404(Job, pk=job_id)
        if job.client != request.user:
            raise PermissionDenied("Not allowed")

        accepted = Proposal.objects.filter(
            job=job, freelancer_id=freelancer_id, status="accepted"
        ).exists()

        if not accepted:
            return Response({"error": "Freelancer must be accepted first"}, status=400)

        member, created = JobTeamMember.objects.get_or_create(
            job=job,
            freelancer_id=freelancer_id
        )

        # auto create chat
        conv = Conversation.objects.filter(
            participants=request.user
        ).filter(participants=freelancer_id).first()

        if not conv:
            conv = Conversation.objects.create()
            conv.participants.add(request.user, freelancer_id)
            conv.save()

        serializer = self.get_serializer(member)
        return Response(serializer.data, status=201)

    def destroy(self, request, *args, **kwargs):
        member = self.get_object()
        if member.job.client != request.user:
            raise PermissionDenied("Not allowed")

        member.delete()
        return Response({"message": "Removed from team"}, status=204)
