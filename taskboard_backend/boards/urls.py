from django.urls import path

from boards.views import (
    BoardDetailApi,
    BoardDetailSpecificApi,
    BoardLabelDetailApi,
    BoardLabelListCreateApi,
    BoardListCreateApi,
    BoardMemberApi,
    BoardMemberDetailApi,
)

urlpatterns = [
    path("", BoardListCreateApi.as_view()),
    path("<int:pk>/", BoardDetailApi.as_view()),
    path("<int:pk>/details/", BoardDetailSpecificApi.as_view()),
    path("<int:board>/members/", BoardMemberApi.as_view()),
    path("<int:board>/members/<int:pk>/", BoardMemberDetailApi.as_view()),
    path("<int:board>/labels/", BoardLabelListCreateApi.as_view()),
    path("<int:board>/labels/<int:pk>/", BoardLabelDetailApi.as_view()),
]