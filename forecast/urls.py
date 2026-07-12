from django.urls import path, include
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('precaution/', views.precaution, name='precaution'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('chatbot/', include('chatbot.urls')),
    # path('water/', include('water.urls')),
]

