from django.urls import path
from .views import RegisterView, MeView, UserVideosView, GetUserProfileView, PersonalDetailsView,  ProfileView,UserProfileView, ChangePasswordView, UserProfileUpdateView, SignUpView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .views import RequestOTPView, VerifyOTPView

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='auth_register'),
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('auth/me/', MeView.as_view(), name='auth_me'),
    path('auth/profile/', ProfileView.as_view(), name='auth_profile'),
    path('auth/change-password/', ChangePasswordView.as_view(), name='auth_change_password'),
    path("personal/", PersonalDetailsView.as_view(), name="personal-details"),

    #mobie
    path('auth/request-otp/', RequestOTPView.as_view(), name='request-otp'),
    path('auth/verify-otp/', VerifyOTPView.as_view(), name='verify-otp'),
    
    path("user/profile/update/", UserProfileUpdateView.as_view(), name="profile"),
    path("user/profile/", UserProfileView.as_view(), name="user_profile"),
    path('signup/', SignUpView.as_view(), name='signup'),
    # path("users/profile/", GetUserProfileView.as_view(), name="get-user-profile"),
    path("users/videos/", UserVideosView.as_view(), name="user-videos"),
    path('users/profile/', GetUserProfileView.as_view(), name='get-user-profile'),

]
