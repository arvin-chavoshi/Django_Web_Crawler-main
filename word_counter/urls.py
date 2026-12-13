from django.urls import path, include
from . import views
from rest_framework.routers import DefaultRouter
from .models import Mail

router = DefaultRouter()

router.register('mail', views.MailApi)

app_name = 'word_counter'

urlpatterns = [
    path('', views.index, name="home"),
    path('home/', views.index, name='home'),
    path('send/', views.send, name='send'),
    path('export/csv/', views.csv_file, name="csv_file"),
    path('export/json/', views.json_file, name="json_file"),
    path('api/', include(router.urls)),
    path('check_obj/<int:job_id>/', views.check_obj, name="check_obj")

]