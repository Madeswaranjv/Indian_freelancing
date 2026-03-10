#serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils.text import slugify

from .models import (
    UserProfile,
    FreelancerProfile,
    Skill,
    Category,
    Job,
    JobAttachment,
    Proposal,
    Conversation,
    Message,
    WorkSubmission,
    Review,
    Tip,
    JobTeamMember,
)

User = get_user_model()


# ============================================================
# USER / AUTH SERIALIZERS
# ============================================================
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    is_client = serializers.BooleanField(write_only=True, required=False, default=False)
    is_freelancer = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = User
        fields = ("username", "email", "password", "password2", "is_client", "is_freelancer")

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password": "Passwords do not match"})
        return attrs

    def create(self, validated_data):
        is_client = validated_data.pop("is_client", False)
        is_freelancer = validated_data.pop("is_freelancer", False)
        validated_data.pop("password2", None)

        with transaction.atomic():
            user = User.objects.create_user(
                **{k: v for k, v in validated_data.items() if k in ["username", "email", "password"]}
            )

            UserProfile.objects.create(
                user=user,
                is_client=is_client,
                is_freelancer=is_freelancer
            )
        return user


class UserSerializer(serializers.ModelSerializer):
    is_client = serializers.SerializerMethodField()
    is_freelancer = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "is_client", "is_freelancer")

    def get_is_client(self, obj):
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.is_client)

    def get_is_freelancer(self, obj):
        profile = getattr(obj, "profile", None)
        return bool(profile and profile.is_freelancer)


# ============================================================
# SKILL / CATEGORY / ATTACHMENT
# ============================================================
class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "name")


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug")


class JobAttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobAttachment
        fields = ("id", "file", "uploaded_at")


# ============================================================
# JOB SERIALIZERS
# ============================================================
class JobListSerializer(serializers.ModelSerializer):
    client = serializers.StringRelatedField()
    skills = SkillSerializer(many=True, read_only=True)
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Job
        fields = (
            "id",
            "title",
            "slug",
            "client",
            "company",
            "location",
            "category",
            "skills",
            "budget_min",
            "budget_max",
            "is_open",
            "created_at",
            "updated_at",
        )


class JobDetailSerializer(serializers.ModelSerializer):
    client = UserSerializer(read_only=True)
    skills = SkillSerializer(many=True, required=False)
    category = CategorySerializer(required=False)
    attachments = JobAttachmentSerializer(many=True, read_only=True)

    team_members = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = (
            "id",
            "title",
            "slug",
            "client",
            "description",
            "company",
            "location",
            "category",
            "skills",
            "attachments",
            "budget_min",
            "budget_max",
            "is_open",
            "created_at",
            "updated_at",
            "team_members",
        )

    def get_team_members(self, obj):
        from .serializers import JobTeamMemberSerializer
        return JobTeamMemberSerializer(obj.team_members.all(), many=True).data

    # ------------------------------------------------------------------
    # CREATE JOB (used when client posts job)
    # ------------------------------------------------------------------
    def create(self, validated_data):
        request = self.context.get("request")

        # Extract skills manually (validated_data will not contain list)
        skills_input = self.initial_data.get("skills", [])
        
        # Extract category manually (only used if client manually sets category)
        category_input = self.initial_data.get("category", None)

        # Create or get category
        category_obj = None
        if isinstance(category_input, dict) and category_input.get("name"):
            category_obj, _ = Category.objects.get_or_create(
                name=category_input["name"],
                defaults={"slug": slugify(category_input["name"])}
            )

        # Create job object
        job = Job.objects.create(
            client=request.user,
            title=validated_data.get("title"),
            description=validated_data.get("description"),
            company=validated_data.get("company"),
            location=validated_data.get("location"),
            category=category_obj,
            budget_min=validated_data.get("budget_min"),
            budget_max=validated_data.get("budget_max"),
            is_open=validated_data.get("is_open", True),
        )

        # Process skills
        skill_objs = []
        for s in skills_input:
            if isinstance(s, dict) and s.get("name"):
                skill_obj, _ = Skill.objects.get_or_create(name=s["name"])
            elif isinstance(s, str):
                skill_obj, _ = Skill.objects.get_or_create(name=s)
            else:
                continue
            skill_objs.append(skill_obj)

        job.skills.set(skill_objs)
        return job

    # ------------------------------------------------------------------
    # UPDATE JOB
    # ------------------------------------------------------------------
    def update(self, instance, validated_data):
        skills_input = self.initial_data.get("skills", None)
        category_input = self.initial_data.get("category", None)

        instance.title = validated_data.get("title", instance.title)
        instance.description = validated_data.get("description", instance.description)
        instance.company = validated_data.get("company", instance.company)
        instance.location = validated_data.get("location", instance.location)
        instance.budget_min = validated_data.get("budget_min", instance.budget_min)
        instance.budget_max = validated_data.get("budget_max", instance.budget_max)
        instance.is_open = validated_data.get("is_open", instance.is_open)

        # Update category
        if isinstance(category_input, dict) and category_input.get("name"):
            cat_obj, _ = Category.objects.get_or_create(
                name=category_input["name"],
                defaults={"slug": slugify(category_input["name"])}
            )
            instance.category = cat_obj

        instance.save()

        # Update skills
        if skills_input is not None:
            skill_objs = []
            for s in skills_input:
                if isinstance(s, dict) and s.get("name"):
                    skill_obj, _ = Skill.objects.get_or_create(name=s["name"])
                elif isinstance(s, str):
                    skill_obj, _ = Skill.objects.get_or_create(name=s)
                else:
                    continue
                skill_objs.append(skill_obj)

            instance.skills.set(skill_objs)

        return instance




# ============================================================
# PROPOSAL SERIALIZERS
# ============================================================
class ProposalSerializer(serializers.ModelSerializer):
    freelancer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Proposal
        fields = ("id", "job", "freelancer", "cover_letter", "amount", "status", "created_at")
        read_only_fields = ("status", "freelancer", "created_at")

    def validate(self, data):
        request = self.context["request"]
        user = request.user
        job = data["job"]

        profile = getattr(user, "profile", None)
        if not (profile and profile.is_freelancer):
            raise serializers.ValidationError("Only freelancers can send proposals.")

        if not job.is_open:
            raise serializers.ValidationError("Job is closed.")

        if Proposal.objects.filter(job=job, freelancer=user).exists():
            raise serializers.ValidationError("You already submitted a proposal.")

        return data

    def create(self, validated_data):
        validated_data["freelancer"] = self.context["request"].user
        return super().create(validated_data)


class ProposalDetailSerializer(serializers.ModelSerializer):
    freelancer = UserSerializer(read_only=True)
    job = JobListSerializer(read_only=True)

    class Meta:
        model = Proposal
        fields = "__all__"


# ============================================================
# FREELANCER PROFILE
# ============================================================
class FreelancerProfileSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)

    class Meta:
        model = FreelancerProfile
        fields = (
            "title",
            "bio",
            "hourly_rate",
            "skills",
            "experience_years",
            "education",
            "credibility_score",

            # EXTRA FIELDS
            "id",
            "user",
        )
        read_only_fields = ("id", "user")



# ============================================================
# MESSAGING
# ============================================================
class MessageSerializer(serializers.ModelSerializer):
    sender = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Message
        fields = ("id", "conversation", "sender", "text", "attachment", "is_read", "created_at")
        read_only_fields = ("id", "sender", "is_read", "created_at")

    def create(self, validated_data):
        request = self.context.get("request")
        if request and hasattr(request, "user"):
            validated_data["sender"] = request.user
        return super().create(validated_data)


class ConversationListSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ("id", "participants", "last_message_at", "last_message", "unread_count", "created_at")

    def get_participants(self, obj):
        request_user = self.context["request"].user
        others = [u for u in obj.participants.all() if u != request_user]
        if not others:
            others = obj.participants.all()
        return [{"id": u.id, "username": u.username} for u in others]

    def get_last_message(self, obj):
        last = obj.messages.order_by("-created_at").first()
        if not last:
            return None
        return {
            "id": last.id,
            "text": last.text[:200],
            "sender": last.sender.username,
            "created_at": last.created_at
        }

    def get_unread_count(self, obj):
        user = self.context["request"].user
        return obj.messages.filter(is_read=False).exclude(sender=user).count()


class ConversationDetailSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    messages = MessageSerializer(many=True, read_only=True)

    class Meta:
        model = Conversation
        fields = ("id", "participants", "last_message_at", "messages", "created_at")

    def get_participants(self, obj):
        return [{"id": u.id, "username": u.username} for u in obj.participants.all()]


# ============================================================
# WORK SUBMISSIONS
# ============================================================
class WorkSubmissionSerializer(serializers.ModelSerializer):
    freelancer = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = WorkSubmission
        fields = ("id", "job", "freelancer", "message", "file", "link", "submitted_at", "is_approved", "approved_at")
        read_only_fields = ("freelancer", "submitted_at", "is_approved", "approved_at")

    def create(self, validated_data):
        validated_data["freelancer"] = self.context["request"].user
        return super().create(validated_data)


# ============================================================
# REVIEWS
# ============================================================
class ReviewSerializer(serializers.ModelSerializer):
    reviewer = serializers.StringRelatedField(read_only=True)
    freelancer = serializers.PrimaryKeyRelatedField(queryset=User.objects.all())

    class Meta:
        model = Review
        fields = ("id", "job", "reviewer", "freelancer", "rating", "text", "created_at")
        read_only_fields = ("reviewer", "created_at")

    def validate(self, attrs):
        job = attrs.get("job")
        request = self.context.get("request")

        if job.client != request.user:
            raise serializers.ValidationError("Only the client who posted the job may review the freelancer.")

        if not (1 <= attrs.get("rating") <= 5):
            raise serializers.ValidationError("Rating must be 1 to 5.")

        return attrs

    def create(self, validated_data):
        validated_data["reviewer"] = self.context["request"].user
        return super().create(validated_data)


# ============================================================
# TIPS
# ============================================================
class TipSerializer(serializers.ModelSerializer):
    from_user = serializers.StringRelatedField(read_only=True)
    to_user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Tip
        fields = ("id", "job", "from_user", "to_user", "amount", "message", "created_at")
        read_only_fields = ("from_user", "to_user", "created_at")

    def validate(self, attrs):
        request = self.context.get("request")
        job = attrs.get("job")

        if job.client != request.user:
            raise serializers.ValidationError("Only the client who posted the job can send a tip.")

        return attrs

    def create(self, validated_data):
        job = validated_data["job"]
        validated_data["from_user"] = self.context["request"].user

        accepted = job.proposals.filter(status="accepted").first()
        if not accepted:
            raise serializers.ValidationError("Cannot tip: No accepted freelancer for this job.")

        validated_data["to_user"] = accepted.freelancer
        return super().create(validated_data)
class JobTeamMemberSerializer(serializers.ModelSerializer):
    freelancer = UserSerializer(read_only=True)

    class Meta:
        model = JobTeamMember
        fields = ("id", "job", "freelancer", "added_at")
        read_only_fields = ("id", "added_at", "freelancer")
