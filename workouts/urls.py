from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('hoy/', views.today, name='today'),
    path('rutinas/<int:routine_id>/iniciar/', views.start_workout, name='start_workout'),
    path('entrenamientos/<int:session_id>/', views.workout_detail, name='workout_detail'),
    path('entrenamientos/<int:session_id>/finalizar/', views.finish_workout, name='finish_workout'),
    path('entrenamientos/<int:session_id>/resumen/', views.workout_summary, name='workout_summary'),
    path(
        'entrenamientos/<int:session_id>/maquinas/<int:machine_id>/',
        views.log_set,
        name='log_set',
    ),
    path('maquinas/', views.machine_list, name='machine_list'),
    path('maquinas/nueva/', views.machine_create, name='machine_create'),
    path('maquinas/<int:pk>/', views.machine_detail, name='machine_detail'),
    path('maquinas/<int:pk>/editar/', views.machine_update, name='machine_update'),
    path('rutinas/', views.routine_list, name='routine_list'),
    path('rutinas/nueva/', views.routine_create, name='routine_create'),
    path('rutinas/<int:routine_id>/datos/', views.routine_update, name='routine_update'),
    path('rutinas/<int:routine_id>/editar/', views.routine_edit, name='routine_edit'),
    path('resumen/', views.summary, name='summary'),
    path('checkin/', views.checkin, name='checkin'),
    path('checkin/<slug:date>/editar/', views.checkin_edit, name='checkin_edit'),
    path('progreso/', views.progress, name='progress'),
    path('progreso/peso/', views.weight_history, name='weight_history'),
    path('machines/', views.machine_list),
    path('machines/new/', views.machine_create),
    path('machines/<int:pk>/', views.machine_detail),
]
