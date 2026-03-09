from django.urls import path
from .views import ChatHistoryView, ChatContactsView, ChatUnreadCountView, chat_page

urlpatterns = [
    path('', chat_page, name='chat_page'),
    path('api/history/', ChatHistoryView.as_view(), name='chat_history_api'),
    path('api/contacts/', ChatContactsView.as_view(), name='chat_contacts_api'),
    path('api/unread-count/', ChatUnreadCountView.as_view(), name='chat_unread_count_api'),
]