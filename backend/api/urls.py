from django.urls import path
from . import views as v

urlpatterns = [
    path('auth/csrf/', v.CsrfView.as_view()), path('auth/login/', v.LoginView.as_view()),
    path('auth/me/', v.MeView.as_view()), path('auth/logout/', v.LogoutView.as_view()),
    path('auth/password/', v.PasswordView.as_view()), path('workflow/', v.WorkflowView.as_view()),
    path('dashboard/', v.DashboardView.as_view()), path('requests/', v.RequestListView.as_view()),
    path('requests/export/', v.RequestCsvView.as_view()), path('requests/<int:pk>/', v.RequestDetailView.as_view()),
    path('requests/<int:pk>/status/', v.StatusView.as_view()), path('requests/<int:pk>/requirements/', v.RequirementListView.as_view()),
    path('requests/<int:pk>/start/', v.StartWorkView.as_view()), path('requests/<int:pk>/owner/', v.ReassignOwnerView.as_view()),
    path('assignees/', v.AssigneeView.as_view()),
    path('requests/<int:pk>/comments/', v.CommentView.as_view()), path('requests/<int:pk>/activities/', v.ActivityView.as_view()),
    path('requests/<int:pk>/traceability/', v.TraceabilityView.as_view()), path('requests/<int:pk>/traceability/export/', v.TraceCsvView.as_view()),
    path('requirements/<int:pk>/', v.RequirementDetailView.as_view()), path('requirements/<int:pk>/cases/', v.CaseListView.as_view()),
    path('cases/<int:pk>/', v.CaseDetailView.as_view()), path('cases/<int:pk>/executions/', v.ExecutionListView.as_view()),
    path('executions/<int:pk>/', v.ExecutionDetailView.as_view()), path('executions/<int:pk>/defects/', v.CreateDefectView.as_view()),
    path('defects/', v.DefectListView.as_view()), path('defects/<int:pk>/', v.DefectDetailView.as_view()),
    path('defects/<int:pk>/assignment/', v.DefectAssignmentView.as_view()), path('defects/<int:pk>/fix/', v.FixView.as_view()),
    path('developers/', v.DeveloperView.as_view()), path('users/', v.UserListView.as_view()), path('users/<int:pk>/', v.UserDetailView.as_view()),
]
