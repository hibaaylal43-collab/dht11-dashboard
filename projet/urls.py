from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('DHT.urls')),  # <-- assure-toi que c'est bien écrit comme ça
]