from rest_framework import serializers
from .models import User, Profile
from django.contrib.auth.password_validation import validate_password
from rest_framework_simplejwt.tokens import RefreshToken

# class ProfileSerializer(serializers.ModelSerializer):
#     avatar_url = serializers.SerializerMethodField()

#     class Meta:
#         model = Profile
#         fields = ['display_name', 'bio', 'avatar', 'avatar_url']
#         read_only_fields = ['avatar_url']

#     def get_avatar_url(self, obj):
#         request = self.context.get('request')
#         if obj.avatar and hasattr(obj.avatar, 'url'):
#             return request.build_absolute_uri(obj.avatar.url)
#         return None


class ProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField()
    email = serializers.EmailField(source="user.email", required=False)   # map to User model
    phone = serializers.CharField(source="user.phone", read_only=True)   # can't change phone
    username = serializers.CharField(source="user.username", required=False, allow_blank=True, allow_null=True)
    # Accept common form-data aliases
    fullName = serializers.CharField(write_only=True, required=False, allow_blank=True)
    full_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    profile_picture = serializers.ImageField(write_only=True, required=False)

    class Meta:
        model = Profile
        fields = [
            "display_name",
            "bio",
            "avatar",
            "avatar_url",
            "email",
            "phone",
            "username",
            "fullName",
            "full_name",
            "profile_picture",
        ]
        read_only_fields = ["avatar_url", "phone"]

    def get_avatar_url(self, obj):
        request = self.context.get("request")
        if obj.avatar and hasattr(obj.avatar, "url"):
            return request.build_absolute_uri(obj.avatar.url)
        return None

    def update(self, instance, validated_data):
        # Extract nested user data (email, username)
        user_data = validated_data.pop("user", {})
        user = instance.user

        updated_user_fields = []
        if "email" in user_data:
            user.email = user_data["email"]
            updated_user_fields.append("email")
        if "username" in user_data:
            user.username = user_data["username"]
            updated_user_fields.append("username")
        if updated_user_fields:
            user.save(update_fields=updated_user_fields)

        # Map fullName/full_name to display_name if provided
        full_name = validated_data.pop("fullName", None) or validated_data.pop("full_name", None)
        if full_name is not None and full_name.strip() != "":
            instance.display_name = full_name.strip()

        # Map profile_picture to avatar if provided
        profile_pic = validated_data.pop("profile_picture", None)
        if profile_pic is not None:
            validated_data["avatar"] = profile_pic

        # Update profile fields
        instance = super().update(instance, validated_data)
         
        # Mark onboarding as completed
        if not instance.onboarding_completed:
            instance.onboarding_completed = True
            instance.save(update_fields=["onboarding_completed"])

        return instance


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'profile']
        read_only_fields = ['id', 'email']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'first_name', 'last_name']

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user

class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class UserProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)

    fullName = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()  # make avatar a full URL

    class Meta:
        model = Profile
        fields = [
            "fullName",
            "username",
            "email",
            "phone",
            "website",
            "location",
            "bio",
            "avatar",
            "first_name",
            "last_name",
            "display_name",
            "followers_count",
            "following_count",
            "videos_count",
            "likes_count",
            "subscription_tier",
        ]
        read_only_fields = [
            "followers_count", "following_count",
            "videos_count", "likes_count"
        ]

    def get_fullName(self, obj):
        return obj.display_name or f"{obj.user.first_name} {obj.user.last_name}".strip()

    def get_username(self, obj):
        return obj.user.username or (obj.user.email.split('@')[0] if obj.user.email else obj.user.phone)

    def get_location(self, obj):
        return obj.country or ''

    def get_avatar(self, obj):
        request = self.context.get('request')
        if obj.avatar:
            return request.build_absolute_uri(obj.avatar.url)  # full URL
        return ''



class UserProfileUpdateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)
    username = serializers.CharField(source="user.username", required=False, allow_blank=True, allow_null=True)
    fullName = serializers.CharField(write_only=True, required=False, allow_blank=True)
    full_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    website = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    profile_picture = serializers.ImageField(write_only=True, required=False)

    class Meta:
        model = Profile
        fields = [
            "email", "username", "first_name", "last_name", "fullName",
            "full_name",
            "display_name", "avatar", "phone", "bio",
            "website", "followers_count", "following_count",
            "videos_count", "likes_count", "subscription_tier",
            "profile_picture",
        ]
        read_only_fields = [
            "followers_count", "following_count", "videos_count", "likes_count"
        ]

    def update(self, instance, validated_data):
        try:
            # Update nested User fields (email is read-only here, but username/first_name/last_name are writable)
            user_data = validated_data.pop("user", {})
            for attr, value in user_data.items():
                setattr(instance.user, attr, value)
            instance.user.save()

            # Map fullName/full_name to display_name if provided
            full_name = validated_data.pop("fullName", None) or validated_data.pop("full_name", None)
            if full_name is not None and full_name.strip() != "":
                instance.display_name = full_name.strip()

            # Handle profile_picture alias -> avatar
            profile_pic = validated_data.pop("profile_picture", None)
            if profile_pic is not None:
                validated_data["avatar"] = profile_pic

            # Update Profile fields
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            instance.save()

            # Mark onboarding as completed on first update if desired
            if not instance.onboarding_completed:
                instance.onboarding_completed = True
                instance.save(update_fields=["onboarding_completed"])

            return instance

        except Exception as e:
            import traceback
            print("------ Serializer Update Error ------")
            print(f"Error: {e}")
            print("Traceback:")
            traceback.print_exc()
            print("Validated data received:", validated_data)
            print("------------------------------------")
            raise e  # re-raise so DRF still returns proper error response

class SignUpSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)
    dateOfBirth = serializers.DateField(write_only=True, required=False, allow_null=True)
    country = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ['email', 'password', 'first_name', 'last_name', 'dateOfBirth', 'country']

    def create(self, validated_data):
        password = validated_data.pop('password')
        date_of_birth = validated_data.pop('dateOfBirth', None)
        country = validated_data.pop('country', '')

        user = User.objects.create_user(**validated_data, password=password)

        # Update profile fields if model supports them
        if hasattr(user, 'profile'):
            if hasattr(user.profile, 'date_of_birth') and date_of_birth:
                user.profile.date_of_birth = date_of_birth
            if hasattr(user.profile, 'country') and country:
                user.profile.country = country
            user.profile.save()

        return user

    def to_representation(self, instance):
        """Return tokens along with user data after signup."""
        refresh = RefreshToken.for_user(instance)
        return {
            "token": str(refresh.access_token),
            "refresh": str(refresh),
            "user": {
                "id": instance.id,
                "email": instance.email,
                "first_name": instance.first_name,
                "last_name": instance.last_name,
            }
        }


class UserViewProfileSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()
    bio = serializers.SerializerMethodField()
    followers = serializers.SerializerMethodField()
    following = serializers.SerializerMethodField()
    videosCount = serializers.SerializerMethodField()
    reelsCount = serializers.SerializerMethodField()
    isVerified = serializers.SerializerMethodField()
    tier = serializers.SerializerMethodField()
    isFollowing = serializers.SerializerMethodField()
    joinedDate = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    website = serializers.SerializerMethodField()

    class Meta:
        model = Profile
        fields = [
            "id", "name", "username", "avatar", "bio", "followers", "following",
            "videosCount", "reelsCount", "isVerified", "tier", "isFollowing",
            "joinedDate", "location", "website"
        ]

    def get_id(self, obj):
        return str(obj.user.id if obj and obj.user else 1)

    def get_name(self, obj):
        return obj.display_name or f"{obj.user.first_name} {obj.user.last_name}".strip() or obj.user.email.split("@")[0]

    def get_username(self, obj):
        return obj.user.username or (obj.user.email.split('@')[0] if obj.user.email else obj.user.phone)

    def get_avatar(self, obj):
        request = self.context.get('request')
        if obj.avatar:
            return request.build_absolute_uri(obj.avatar.url)  # full URL
        return ''

    def get_bio(self, obj):
        return obj.bio or "Content creator and video enthusiast"

    def get_followers(self, obj):
        return obj.followers_count 

    def get_following(self, obj):
        return obj.following_count

    def get_videosCount(self, obj):
        return obj.videos_count 

    def get_reelsCount(self, obj):
        return obj.videos.filter(is_reel=True).count() if hasattr(obj, "videos") else 0

    def get_isVerified(self, obj):
        return False# Replace with real verification logic if available

    def get_tier(self, obj):
        return obj.subscription_tier 

    def get_isFollowing(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated and hasattr(request.user, "profile"):
            return obj.followers.filter(follower=request.user.profile).exists()
        return False

    def get_joinedDate(self, obj):
        return obj.user.date_joined.strftime("%Y-%m-%d") if obj.user.date_joined else "2023-01-15"

    def get_location(self, obj):
        return obj.country or "Global"

    def get_website(self, obj):
        return obj.website or f"https://{self.get_username(obj)}.com"




class RequestOTPSerializer(serializers.Serializer):
    mobile = serializers.CharField(max_length=20)

class VerifyOTPSerializer(serializers.Serializer):
    mobile = serializers.CharField(max_length=20)
    code = serializers.CharField(max_length=8)




class PersonalDetailsSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", required=False)
    username = serializers.CharField(source="user.username", required=False, allow_blank=True, allow_null=True)
    first_name = serializers.CharField(source="user.first_name", required=False)
    last_name = serializers.CharField(source="user.last_name", required=False)
    fullName = serializers.CharField(write_only=True, required=False, allow_blank=True)
    full_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    profile_picture = serializers.ImageField(write_only=True, required=False)

    class Meta:
        model = Profile
        fields = [
            "email", "username", "first_name", "last_name",
            "display_name", "bio", "phone",
            "date_of_birth", "country",
            "avatar", "profile_picture",
            "fullName", "full_name",
        ]

    def update(self, instance, validated_data):
        # Update user fields (email, username, names)
        user_data = validated_data.pop("user", {})
        for attr, value in user_data.items():
            setattr(instance.user, attr, value)
        instance.user.save()

        # Map full name aliases to display_name if provided
        full_name = validated_data.pop("fullName", None) or validated_data.pop("full_name", None)
        if full_name is not None and full_name.strip() != "":
            instance.display_name = full_name.strip()

        # Handle profile_picture alias -> avatar
        profile_pic = validated_data.pop("profile_picture", None)
        if profile_pic is not None:
            validated_data["avatar"] = profile_pic

        # Update profile fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Mark onboarding as completed on first update if desired
        if not instance.onboarding_completed:
            instance.onboarding_completed = True
            instance.save(update_fields=["onboarding_completed"])

        return instance