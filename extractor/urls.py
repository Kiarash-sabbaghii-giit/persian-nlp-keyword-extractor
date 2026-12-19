from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('extract/', views.extract_view, name='extract'),
    path('history/', views.history_view, name='history'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
]