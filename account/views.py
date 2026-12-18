from django.shortcuts import render,redirect,reverse
from django.views.generic import View
from django.contrib.auth import authenticate,login,logout
from django.utils import timezone
from django.conf import settings 
from django.contrib.auth.mixins import LoginRequiredMixin

from django.db import transaction
from django.db.models import F

import secrets
from datetime import timedelta
from random import randint
from kavenegar import *
from uuid import uuid4

from drf_spectacular.utils import extend_schema
from drf_spectacular.utils import OpenApiResponse

from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser,FormParser,JSONParser
from rest_framework.response import Response
from rest_framework import status
from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import AllowAny,IsAuthenticated

from .forms import LoginForm,RegisterForm,CheckOtpForm,ProfileForm
from .serializers import (
    AuthUserSerializer,
    LoginResponseSerializer,
    CheckOtpSerializer,
    SendOtpSerializer,LogoutSerializer,ProfileSerializer
)
from .models import Otp,User,otp_expiration,Profile
from .exceptions import InvalidOTPException,OTPExpiredException,OTPMaxAttemptsException

                            # import 
# |===================================================================================|
                            #  api

class UserView(APIView):
    serializer_class = AuthUserSerializer
    parser_classes = (MultiPartParser, )
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        serializer=AuthUserSerializer(instance=user)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    def put(self, request):
        user=request.user
        serializer = AuthUserSerializer(data=request.data, instance=user)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# class OtpApiView(APIView):
#     serializer_class = OtpSerializer 
#     def get(self, request):
#         queryset = Otp.objects.all()
#         serializer=OtpSerializer(instance=queryset, many=True)
#         return Response(serializer.data, status=status.HTTP_200_OK)

class OtpApiViewSet(ModelViewSet):
    queryset = Otp.objects.all()
    serializer_class = LoginResponseSerializer



class SendOtpAPIView(APIView):
    permission_classes = [AllowAny]

    serializer_class = SendOtpSerializer

    def post(self, request):
        serializer = SendOtpSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        phone = serializer.validated_data["phone"].strip()

        randcode = randint(100000, 999999)

        try:
            api = KavenegarAPI(settings.KAVENEGAR_API_KEY)

            params = {
                'receptor': phone,
                'template': 'login',
                'token': randcode,
                'type': 'sms',
            }

            api.verify_lookup(params)

        except (APIException, HTTPException) as e:
            return Response(
                {"success": False, "message": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        token = str(uuid4())

        Otp.objects.update_or_create(
            phone=phone,
            defaults={
                'token': token,
                'code': randcode,
                'expiration_code': otp_expiration()
            }
        )

        return Response({
            "success": True,
            "message": "OTP sent successfully"
        }, status=status.HTTP_200_OK)




MAX_ATTEMPTS = 5   # فیلد attempts = IntegerField(default=0) به Otp اضافه کنید

class VerifyOtpAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "otp_verify"

    @extend_schema(
        request=CheckOtpSerializer,
        responses={
            200: LoginResponseSerializer,
            400: OpenApiResponse(description="Invalid or expired OTP"),
            429: OpenApiResponse(description="Maximum OTP attempts exceeded"),
        }
    )
    def post(self, request):
        s = CheckOtpSerializer(data=request.data)
        s.is_valid(raise_exception=True)

        phone = s.validated_data["phone"].strip()
        code = int(s.validated_data["otp"])

        with transaction.atomic():
            otp = (
                Otp.objects.select_for_update()
                .filter(
                    phone=phone,
                    expiration_code__gt=timezone.now()
                )
                .first()
            )

            if otp is None:
                raise OTPExpiredException()

            if otp.attempts >= MAX_ATTEMPTS:
                raise OTPMaxAttemptsException()

            if otp.code != code:
                Otp.objects.filter(pk=otp.pk).update(
                    attempts=F("attempts") + 1
                )
                raise InvalidOTPException()

            user, _ = User.objects.get_or_create(
                phone=phone,
                defaults={
                    "fullname": "",
                    "is_verified": True
                }
            )

            if not user.is_verified:
                user.is_verified = True
                user.save(update_fields=["is_verified"])

            otp.delete()

        refresh = RefreshToken.for_user(user)

        return Response({
            "success": True,
            "message": "Login successful",
            "data": {
                "access_token": str(refresh.access_token),
                "refresh_token": str(refresh),
                "token_type": "Bearer",
                "expires_in": int(
                    refresh.access_token.lifetime.total_seconds()
                ),
                "user": AuthUserSerializer(user).data,
            },
        }, status=status.HTTP_200_OK)

    
class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    serializer_class = ProfileSerializer

    def get_profile(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        return profile

    @extend_schema(responses=ProfileSerializer)
    def get(self, request):
        serializer = ProfileSerializer(
            self.get_profile(request), context={"request": request}
        )
        return Response(serializer.data)

    @extend_schema(request=ProfileSerializer, responses=ProfileSerializer)
    def patch(self, request):
        serializer = ProfileSerializer(
            self.get_profile(request), data=request.data,
            partial=True, context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    put = patch

    



# |=============================================================================|
                                # logoutAPI

class LogoutApiView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=LogoutSerializer, responses={200: None})
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            if str(token['user_id']) != str(request.user.id):
                return Response(
                    {'success': False, 'message': 'Token does not belong to you'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            token.blacklist()

            return Response({
                'success': True,
                'message': 'Logout successful'
            }, status=status.HTTP_200_OK)

        except TokenError:
            return Response({
                'success': False,
                'message': 'Invalid or expired token'
            }, status=status.HTTP_400_BAD_REQUEST)





                                # API
# ________________________________________________________________________________
# |                      |                 |                                      |
# |_______________________________________________________________________________|
                                # LOGIN

class UserLogin(View):
    """User login is the get & post"""
    def get(self, request):
        form = LoginForm()
        return render(request, 'account/login.html', {'form':form})

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            cd =form.cleaned_data
            user = authenticate(username = cd['phone'], password= cd['password'])
            if user is not None:
                login(request, user)
                next_page = request.GET.get('next')
                if next_page :
                    return redirect(next_page)
                return redirect('/')
            else:
                form.add_error("phone","invalid user data")
        else:
            form.add_error("phone", "invalid data")
        
        return render(request, 'account/login.html', {'form': form})

class RegisterView(View):
    def get(self, request):
        form = RegisterForm()
        return render(request, 'account/register.html',{'form':form})

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            randcode = randint(100000, 999999)
            try:
                api = KavenegarAPI(settings.KAVENEGAR_API_KEY)
                params = {
                    'receptor': cd["phone"],
                    'template': 'login',
                    'token': randcode,
                    'type': 'sms',#sms vs call
                }   
                response = api.verify_lookup(params)
                print(response)
            except APIException as e: 
                print(e)
            except HTTPException as e: 
                print(e)
            token = str(uuid4())
            Otp.objects.update_or_create(phone=cd['phone'], defaults={
                'token': token,
                'code':randcode,
                'expiration_code': otp_expiration()
            })
            print(randcode)
            return redirect(reverse('account:check_otp') + f'?token={token}')
        else:
            form.add_error('phone', 'invalid data')
            return render(request, 'account/otp_login.html', {'form':form})

class CheckOtpView(View):
    def get(self, request):
        form = CheckOtpForm()
        return render(request, 'account/check_otp.html', {'form': form})

    def post(self, request):
        token = request.GET.get('token')
        form = CheckOtpForm(request.POST)

        if form.is_valid():
            cd = form.cleaned_data
            try:
                otp = Otp.objects.get(
                    token=token,
                    code=cd['code'],
                    expiration_code__gt=timezone.now()
                )
                user, created = User.objects.get_or_create(phone=otp.phone)
                login(request, user)
                otp.delete()  # بعد از استفاده حذف بشه
                return redirect('/')
            except Otp.DoesNotExist:
                form.add_error('code', 'کد وارد شده نامعتبر یا منقضی شده است')
        else:
            form.add_error('code', 'اطلاعات نامعتبر است')

        return render(request, 'account/check_otp.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect('/')


class ProfileView(LoginRequiredMixin, View):
    login_url = "account:login"

    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = ProfileForm(instance=profile)
        return render(request, "account/profile.html", {"form": form, "profile": profile})

    def post(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            return redirect("account:profile")
        return render(request, "account/profile.html", {"form": form, "profile": profile})

