from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('api/ultima-lectura/', views.api_ultima_lectura, name='api_ultima_lectura'),
    path('api/grafica/', views.api_grafica, name='api_grafica'),
    path('historial/', views.historial, name='historial'),
    path('configuracion/', views.configuracion, name='configuracion'),
]

