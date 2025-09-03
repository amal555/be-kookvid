from rest_framework import generics, status, permissions
from rest_framework.response import Response
from .serializers import (
    UserSerializer, RegisterSerializer, ProfileSerializer, PersonalDetailsSerializer, 
    UserProfileSerializer, UserViewProfileSerializer, ChangePasswordSerializer, 
    SignUpSerializer, UserProfileUpdateSerializer, RequestOTPSerializer, VerifyOTPSerializer
)
from .models import User, Profile, MobileOTP
from mediastore.models import Follow, Video
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import NotAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.http import Http404
from rest_framework.views import APIView
from mediastore.serializers import VideoDetailSerializer
from mediastore.pagination import CustomPageNumberPagination
from django.core.paginator import Paginator
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction

User = get_user_model()

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)

    def get_object(self):
        return self.request.user.profile

class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = ChangePasswordSerializer
    model = User
    permission_classes = [IsAuthenticated]

    def get_object(self, queryset=None):
        return self.request.user

    def update(self, request, *args, **kwargs):
        self.object = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not self.object.check_password(serializer.validated_data.get('old_password')):
            return Response({'old_password': ['Wrong password.']}, status=status.HTTP_400_BAD_REQUEST)
        self.object.set_password(serializer.validated_data.get('new_password'))
        self.object.save()
        return Response({'detail': 'Password updated successfully'})


from rest_framework.generics import RetrieveUpdateAPIView

class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [AllowAny]  # Allow any to view, but only owner can update
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        # If username is provided in query params, get that user's profile
        username = self.request.query_params.get('username')
        if username:
            try:
                if str(username).isdigit():
                    profile = Profile.objects.get(user__id=int(username))
                else:
                    profile = Profile.objects.get(
                        Q(user__username__iexact=username) | 
                        Q(user__email__iexact=username)
                    )
                
                # Update counts - only update fields that exist on the model
                profile.videos_count = profile.videos.count()
                profile.likes_count = sum(video.likes_count for video in profile.videos.all())
                profile.save(update_fields=['videos_count', 'likes_count'])
                
                return profile
            except Profile.DoesNotExist:
                raise Http404("User not found")
        
        # If no username provided, return current user's profile (requires auth)
        if not self.request.user.is_authenticated:
            raise NotAuthenticated("Authentication required to view your profile")
            
        profile = self.request.user.profile
        # Update counts for current user - only update fields that exist on the model
        profile.videos_count = profile.videos.count()
        profile.likes_count = sum(video.likes_count for video in profile.videos.all())
        profile.save(update_fields=['videos_count', 'likes_count'])
        
        return profile



class UserProfileUpdateView(RetrieveUpdateAPIView):
    serializer_class = UserProfileUpdateSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        try:
            return self.request.user.profile
        except Exception as e:
            # Print error in console for debugging
            print(f"[UserProfileUpdateView] Error fetching profile: {e}")
            # Optionally return a DRF error response
            raise

    def update(self, request, *args, **kwargs):
        try:
            return super().update(request, *args, **kwargs)
        except Exception as e:
            print(f"[UserProfileUpdateView] Error updating profile: {e}")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)



class SignUpView(generics.CreateAPIView):
    serializer_class = SignUpSerializer
    permission_classes = [AllowAny]


from rest_framework.views import APIView
from django.db.models import Q
from mediastore.models import Video

# class GetUserProfileView(APIView):
#     permission_classes = [AllowAny]

#     def post(self, request):
#         username = request.data.get("username")
#         if not username:
#             return Response({"error": "Username is required"}, status=status.HTTP_400_BAD_REQUEST)

#         profile = get_object_or_404(
#             Profile,
#             Q(user__email=username) | Q(user__email__startswith=f"{username}@")
#         )
#         serializer = UserViewProfileSerializer(profile, context={"request": request})
#         return Response({"user": serializer.data})

from django.core.paginator import Paginator

class UserVideosView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username")
        page = int(request.data.get("page", 1))
        limit = int(request.data.get("limit", 12))
        video_type = request.data.get("type", "all")  # videos, reels, all

        if not username:
            return Response({"error": "Username is required"}, status=400)

        profile = get_object_or_404(Profile, Q(user__email=username) | Q(user__email__startswith=f"{username}@"))

        videos_qs = Video.objects.filter(creator=profile).order_by("-created_at")

        if video_type == "reels":
            videos_qs = videos_qs.filter(is_reel=True)
        elif video_type == "videos":
            videos_qs = videos_qs.filter(is_reel=False)

        total = videos_qs.count()

        paginator = Paginator(videos_qs, limit)
        page_obj = paginator.get_page(page)

        videos_data = [
            {
                "id": str(video.id),
                "title": video.title,
                "thumbnail": video.thumbnail.url if video.thumbnail else None,
                "duration": str(video.duration) if video.duration else None,
                "views": f"{video.views}K" if video.views >= 1000 else str(video.views),
                "likes": f"{video.likes_count}K" if video.likes_count >= 1000 else str(video.likes_count),
                "uploadedAt": video.created_at.strftime("%Y-%m-%d"),
                "isReel": video.is_reel
            }
            for video in page_obj.object_list
        ]

        return Response({
            "videos": videos_data,
            "hasMore": page_obj.has_next(),
            "total": total
        })


# mobile number authenticaticon using jwt
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.utils import timezone
from .serializers import RequestOTPSerializer, VerifyOTPSerializer
from .models import MobileOTP
from .utils import create_and_send_otp
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from django.db import transaction

User = get_user_model()

# replace this with your actual SMS sender
def fake_sms_sender(mobile, message):
    # For production: integrate Twilio or other SMS provider.
    # For dev: log the message so you can read OTP in console
    print(f"[SMS to {mobile}]: {message}")

class RequestOTPView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RequestOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # breakpoint()  
        mobile = serializer.validated_data['mobile']

        # Create & send OTP. Pass your real SMS sender here.
        # If you want to allow returning code in response during dev, change create_and_send_otp usage.
        code = create_and_send_otp(mobile, send_sms_func=fake_sms_sender)
        # If create_and_send_otp returns `None` (real flow), we don't return code to client
        response_data = {"detail": "OTP sent"}
        # For dev/testing, if code returned, include it:
        if code:
            response_data['code'] = code

        return Response(response_data, status=status.HTTP_200_OK)


class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        mobile = serializer.validated_data['mobile']
        code = serializer.validated_data['code']

        # Find latest unused OTP
        # otp = MobileOTP.objects.filter(
        #     mobile=mobile, code=code, used=False
        # ).order_by('-created_at').first()

        # if not otp:
        #     return Response({"detail": "Invalid code"}, status=status.HTTP_400_BAD_REQUEST)

        # if otp.is_expired():
        #     return Response({"detail": "OTP expired"}, status=status.HTTP_400_BAD_REQUEST)

        # otp.mark_used()

        try:
            # Check if profile exists
            profile = Profile.objects.filter(phone=mobile).select_related("user").first()
            if profile:
                user = profile.user
            else:
                # 👉 New user → create with phone as main identifier
                user = User.objects.create_user(phone=mobile, password=None)

                # profile auto-created via signal, but just in case
                profile, _ = Profile.objects.get_or_create(user=user)
                profile.phone = mobile
                profile.save()

        except Exception as exc:
            return Response(
                {"detail": "Server error while creating or retrieving user", "error": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # Issue JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "phone": profile.phone,
                    "email": user.email,  # may be None until user enters it
                    "onboarding_completed": profile.onboarding_completed,
                },
            },
            status=status.HTTP_200_OK,
        )


class PersonalDetailsView(generics.UpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_object(self):
        return self.request.user.profile

    # accept POST instead of PUT/PATCH
    def post(self, request, *args, **kwargs):
        return self.update(request, *args, **kwargs)





# In accounts/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.db.models import Q
from django.shortcuts import get_object_or_404
from .models import Profile
from .serializers import UserViewProfileSerializer, UserProfileSerializer
from mediastore.models import Video

class GetUserProfileView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        username = request.query_params.get("username")
        if not username:
            return Response({"error": "Username is required"}, status=status.HTTP_400_BAD_REQUEST)
        return self.get_profile_response(username, request)

    def post(self, request):
        username = request.data.get("username")
        if not username:
            return Response({"error": "Username is required"}, status=status.HTTP_400_BAD_REQUEST)
        return self.get_profile_response(username, request)

    def get_profile_response(self, username, request):
        try:
            # Get profile by username or email
            profile = Profile.objects.get(
                Q(user__username__iexact=username) | 
                Q(user__email__iexact=username)
            )
            
            # Get the serialized data
            serializer = UserViewProfileSerializer(profile, context={"request": request})
            
            # Format the response as needed
            return Response({"user": serializer.data})
            
        except Profile.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
            
        except Exception as e:
            return Response(
                {"error": "An error occurred while fetching profile"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserVideosView(APIView):
    permission_classes = [AllowAny]
    pagination_class = CustomPageNumberPagination

    @property
    def paginator(self):
        if not hasattr(self, '_paginator'):
            if self.pagination_class is None:
                self._paginator = None
            else:
                self._paginator = self.pagination_class()
        return self._paginator

    def paginate_queryset(self, queryset):
        if self.paginator is None:
            return None
        return self.paginator.paginate_queryset(queryset, self.request, view=self)

    def get_paginated_response(self, data):
        assert self.paginator is not None
        return self.paginator.get_paginated_response(data)

    def post(self, request):
        username = request.data.get("username")
        page = int(request.data.get("page", 1))
        limit = int(request.data.get("limit", 12))
        video_type = request.data.get("type", "all").lower()  # videos, reels, all

        if not username:
            return Response(
                {"error": "Username is required"}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Get user profile by username or email
            profile = Profile.objects.get(
                Q(user__username__iexact=username) | 
                Q(user__email__iexact=username)
            )
        except Profile.DoesNotExist:
            return Response(
                {"error": "User not found"}, 
                status=status.HTTP_404_NOT_FOUND
            )

        # Base queryset for user's videos
        videos_qs = Video.objects.filter(creator=profile).order_by("-created_at")

        # Apply video type filter
        if video_type == "reels":
            videos_qs = videos_qs.filter(is_reel=True)
        elif video_type == "videos":
            videos_qs = videos_qs.filter(is_reel=False)
        # else: "all" - no filter needed

        # Paginate the queryset
        page_obj = self.paginate_queryset(videos_qs)
        if page_obj is not None:
            serializer = VideoDetailSerializer(
                page_obj,
                many=True,
                context={
                    'request': request,
                    'user': request.user
                }
            )
            return self.get_paginated_response({
                "videos": serializer.data,
                "hasMore": self.paginator.page.has_next(),
                "total": videos_qs.count()
            })

        # If no pagination, return all results (shouldn't happen with default settings)
        serializer = VideoDetailSerializer(
            videos_qs,
            many=True,
            context={
                'request': request,
                'user': request.user
            }
        )
        return Response({
            "videos": serializer.data,
            "hasMore": False,
            "total": videos_qs.count()
        })