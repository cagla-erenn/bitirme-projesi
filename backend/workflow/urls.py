from django.urls import path
from . import views

app_name = 'workflow'
urlpatterns = [
    path('legacy/', views.dashboard, name='dashboard'),
    path('talepler/', views.request_list, name='request_list'),
    path('talepler/yeni/', views.request_create, name='request_create'),
    path('talepler/disari-aktar/', views.export_csv, name='export_csv'),
    path('talepler/<int:pk>/', views.request_detail, name='request_detail'),
    path('talepler/<int:pk>/duzenle/', views.request_edit, name='request_edit'),
    path('talepler/<int:pk>/yorum/', views.comment_create, name='comment_create'),
    path('talepler/<int:pk>/izlenebilirlik/', views.traceability_report, name='traceability_report'),
    path('talepler/<int:pk>/izlenebilirlik/csv/', views.traceability_csv, name='traceability_csv'),
    path('talepler/<int:pk>/durum/', views.request_transition, name='request_transition'),
    path('talepler/<int:request_id>/gereksinim/yeni/', views.requirement_form, name='requirement_create'),
    path('talepler/<int:request_id>/gereksinim/<int:pk>/', views.requirement_form, name='requirement_edit'),
    path('gereksinimler/<int:requirement_id>/senaryo/yeni/', views.case_form, name='case_create'),
    path('gereksinimler/<int:requirement_id>/senaryo/<int:pk>/', views.case_form, name='case_edit'),
    path('senaryolar/<int:pk>/', views.case_detail, name='case_detail'),
    path('senaryolar/<int:case_id>/sonuc/', views.execution_create, name='execution_create'),
    path('sonuclar/<int:pk>/', views.execution_detail, name='execution_detail'),
    path('sonuclar/<int:execution_id>/hata/yeni/', views.defect_create, name='defect_create'),
    path('hatalar/', views.defect_list, name='defect_list'),
    path('hatalar/<int:pk>/', views.defect_detail, name='defect_detail'),
    path('hatalar/<int:pk>/duzeltme/', views.defect_fix, name='defect_fix'),
    path('hatalar/<int:pk>/ata/', views.defect_assign, name='defect_assign'),
    path('hatalar/<int:defect_id>/senaryo/<int:case_id>/yeniden-test/', views.execution_create, name='defect_retest'),
    path('kullanicilar/', views.user_list, name='user_list'),
    path('kullanicilar/yeni/', views.user_form, name='user_create'),
    path('kullanicilar/<int:pk>/', views.user_form, name='user_edit'),
]
