from django.urls import path
from . import views
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView
)

app_name = 'account'

urlpatterns = [
    
    path("login/", views.UserLogin.as_view(), name='user_login'),
    path("register/", views.RegisterView.as_view(), name='register'),
    path("otp/", views.CheckOtpView.as_view(), name='check_otp'),
    path("logout/", views.user_logout, name='user_logout'),
    path("profile/", views.ProfileView.as_view(),name='profile'),

    path("login_api/", TokenObtainPairView.as_view(), name='login_api'),
    path("logout_api/", views.LogoutApiView.as_view(), name='logout_api'),
    path("refresh_api/", TokenRefreshView.as_view(), name='refresh_api'),
    path("profile_api/", views.ProfileAPIView.as_view(), name='profile_api'),
    

    path('otp_api/',views.OtpApiViewSet.as_view({'get': 'list'}),name='otp_api'),
    path('verify-otp/',views.VerifyOtpAPIView.as_view(),name='verify_otp_api'),
    ]  