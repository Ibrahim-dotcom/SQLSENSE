from django.urls import path
from . import views

urlpatterns = [
    path('connect/', views.connect_database, name='connect_database'),
    path('query/', views.execute_natural_query, name='execute_natural_query'),
    path('tables/', views.get_database_tables, name='get_database_tables'),
]
