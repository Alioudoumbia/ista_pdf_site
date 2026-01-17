from django.urls import path
from .views import HomeView, DashboardView, ChildDetailView, profile, LinkChildView, confirm_link_child, NotificationListView, mark_notification_read, check_new_notifications, api_support_chat, check_version, api_login, api_register, api_schools
from . import views

app_name = 'school'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('child/<int:pk>/', ChildDetailView.as_view(), name='child_detail'),
    path('profile/', profile, name='profile'),
    path('link-child/', LinkChildView.as_view(), name='link_child'),
    path('link-child/confirm/', confirm_link_child, name='confirm_link_child'),
    path('notifications/', NotificationListView.as_view(), name='notifications'),
    path('notifications/<int:pk>/read/', mark_notification_read, name='mark_notification_read'),
    path('api/check-notifications/', check_new_notifications, name='check_new_notifications'),
    path('api/support-chat/', api_support_chat, name='api_support_chat'),
    path('api/check-version/', check_version, name='check_version'),
    path('api/login/', api_login, name='api_login'),
    path('api/register/', api_register, name='api_register'),
    path('api/schools/', api_schools, name='api_schools'),
]
