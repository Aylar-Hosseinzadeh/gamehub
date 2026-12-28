from django.urls import path

from . import views

urlpatterns = [
    path('', views.game_list, name='game_list'),
    path('add/', views.add_game, name='game_add'),

    path(
        '<int:pk>/review/',
        views.add_review,
        name='add_review'
    ),

    path(
        '<int:pk>/review/edit/',
        views.edit_review,
        name='edit_review'
    ),

    path(
        '<int:pk>/review/delete/',
        views.delete_review,
        name='delete_review'
    ),
    
    path(
        '<int:pk>/review/<int:review_pk>/comment/',
        views.add_comment,
        name='add_comment'
    ),

    path(
        '<int:pk>/review/<int:review_pk>/comment/<int:comment_pk>/edit/',
        views.edit_comment,
        name='edit_comment'
    ),

    path(
        '<int:pk>/review/<int:review_pk>/comment/<int:comment_pk>/delete/',
        views.delete_comment,
        name='delete_comment'
    ),

    path('<int:pk>/', views.detail, name='game_detail'),

    path(
        '<int:pk>/add_to_library/',
        views.add_to_library,
        name='add_to_library',
    ),

    path(
        '<int:pk>/remove_from_library/',
        views.remove_from_library,
        name='remove_from_library',
    ),

    path(
        "profiles/<str:username>/edit/",
        views.edit_profile,
        name="edit_profile"
    ),
]
