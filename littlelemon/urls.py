from django.contrib import admin
from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token
from restaurant import auth_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('restaurant.urls')),
    path('auth/token/login/', obtain_auth_token),
    path('auth/users/', auth_views.register),
    path('auth/users/me/', auth_views.me),
]