from django.urls import path
from . import views

urlpatterns = [
    path('', views.index_view, name='index'),
    path('hot/', views.hot_questions_view, name='hot_questions'),
    path('tag/<str:tag_name>/', views.tag_questions, name='tag_questions'),
    path('question/<int:question_id>/', views.question_view, name='question_detail'),
    path('question/<int:question_id>/answer/', views.add_answer_view, name='add_answer'),
    path('ask/', views.ask_view, name='ask'),
    path('question/<int:question_id>/like/', views.like_question, name='like_question'),
    path('answer/<int:answer_id>/like/', views.like_answer, name='like_answer'),
    path('question/<int:question_id>/mark-correct/', views.mark_correct_answer, name='mark_correct'),
]
urlpatterns += [
    path('search/suggestions/', views.search_suggestions, name='search_suggestions'),
]


