from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from . import views
from . import views_new

urlpatterns = [
   path("", views.get_login, name="login"),
   path("logout", views.logout_request, name="logout"),
   path("register", views.register, name="register"),
   path("index", views.index, name="index"),
   path("activity", views.get_activity_page, name="activity"),
   path("members", views.get_members, name="members"),
   path("create_class", views.create_class, name="create_class"),
   path("new_activity", views.get_new_activity, name="new_activity"),
   path("get_chat", views.get_chat_stream, name="chat"),
   path('download-messages/', views.download_total_messages, name='download_total_messages'),
   path('delete_class', views.delete_class, name='delete_class'),
   path('delete_student', views.delete_student, name='delete_student'),
   path('delete_activity', views.delete_activity, name='delete_activity'),
   path('student_chat/<int:user_id>/<int:group_id>/', views.get_student_chat, name='student_chat'),
   path("library", views.get_library, name="library"),
   path("new_from_library", views.new_from_library, name="new_from_library"),
   path("download_dataset/<int:activity_id>", views.download_dataset, name="download_dataset"),
   path("generate_lesson", views_new.generate_lesson, name="generate_lesson")
] + static(settings.STATIC_URL_BASE, document_root=settings.STATIC_ROOT)
