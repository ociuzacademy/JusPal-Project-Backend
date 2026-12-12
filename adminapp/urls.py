from django.urls import path
from . import views

urlpatterns = [
    # ── Admin Auth ─────────────────────────────────────────────────────────────
    path('', views.admin_login, name='admin_login'),
    path('admin_index/', views.admin_index, name='admin_index'),
    path('admin_logout/', views.admin_logout, name='admin_logout'),
    path('admin_profile/', views.admin_profile, name='admin_profile'),
    
    # ── Category Management ────────────────────────────────────────────────────
    path('add_category/', views.add_category, name='add_category'),
    path('category_list/', views.category_list, name='category_list'),
    path('edit_category/<int:category_id>/',  views.edit_category, name='edit_category'),
    path('delete_category/<int:category_id>/', views.delete_category, name='delete_category'),

    # ── Officer Management (Admin) ─────────────────────────────────────────────
    path('add_officer/', views.add_officer, name='add_officer'),
    path('list_officers/', views.list_officers, name='list_officers'),
    path('edit_officer/<int:officer_id>/', views.edit_officer, name='edit_officer'),
    path('delete_officer/<int:officer_id>/', views.delete_officer, name='delete_officer'),

    # ── User Management (Admin) ────────────────────────────────────────────────
    path('list_users/', views.list_users, name='list_users'),
    path('delete_user/<int:user_id>/', views.delete_user, name='delete_user'),

    # ── Feedback (Admin) ───────────────────────────────────────────────────────
    path('feedback/', views.feedback_list, name='feedback_list'),

    # ── Complaint Management (Admin) ───────────────────────────────────────────
    path('complaints/', views.complaint_list, name='complaint_list'),
    path('complaints/<int:complaint_pk>/', views.complaint_detail, name='complaint_detail'),
    path('complaints/<int:complaint_pk>/assign/', views.assign_complaint_officer, name='assign_complaint_officer'),

    # ── Legal Awareness Content (Admin) ────────────────────────────────────────
    path('awareness/articles/', views.article_list, name='article_list'),
    path('awareness/articles/add/', views.add_article, name='add_article'),
    path('awareness/articles/<int:article_id>/edit/', views.edit_article, name='edit_article'),
    path('awareness/articles/<int:article_id>/toggle/', views.toggle_article_publish, name='toggle_article_publish'),
    path('awareness/articles/<int:article_id>/delete/', views.delete_article, name='delete_article'),

    path('awareness/faqs/', views.faq_list, name='faq_list'),
    path('awareness/faqs/add/', views.add_faq, name='add_faq'),
    path('awareness/faqs/<int:faq_id>/edit/', views.edit_faq, name='edit_faq'),
    path('awareness/faqs/<int:faq_id>/delete/', views.delete_faq, name='delete_faq'),

    path('awareness/infographics/', views.infographic_list, name='infographic_list'),
    path('awareness/infographics/add/', views.add_infographic, name='add_infographic'),
    path('awareness/infographics/<int:infographic_id>/edit/', views.edit_infographic, name='edit_infographic'),
    path('awareness/infographics/<int:infographic_id>/delete/', views.delete_infographic, name='delete_infographic'),
]
