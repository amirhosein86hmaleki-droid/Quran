from django.urls import path
from .import views

app_name = "home"

urlpatterns = [
    path('',views.TemplateHome.as_view(), name='home'),
]