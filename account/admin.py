from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from account.models import User, Otp, Profile
from .forms import UserCreationForm, UserChangeForm


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    inlines = [ProfileInline]

    list_display = ["phone", "email", "is_staff", "is_verified", "is_active", "created_at"]
    list_filter = ["is_staff", "is_verified", "is_active"]
    fieldsets = [
        (None, {"fields": ["phone", "password"]}),
        ("اطلاعات", {"fields": ["email"]}),
        ("دسترسی ها", {"fields": ["is_active", "is_staff", "is_superuser",
                                  "is_verified", "groups", "user_permissions"]}),
        ("زمان‌ها", {"fields": ["last_login", "created_at", "updated_at", "deleted_at"]}),
    ]
    add_fieldsets = [
        (None, {"classes": ["wide"],
                "fields": ["phone", "email", "password1", "password2"]}),
    ]
    readonly_fields = ["created_at", "updated_at", "last_login"]
    search_fields = ["phone", "email"]
    ordering = ["phone"]
    filter_horizontal = ["groups", "user_permissions"]


@admin.register(Otp)
class OtpAdmin(admin.ModelAdmin):
    list_display = ["phone", "attempts", "expiration_code"]
    search_fields = ["phone"]
    readonly_fields = ["code", "created_at"]

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display= ['fullname', 'age']