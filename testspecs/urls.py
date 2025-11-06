from django.urls import path
from . import views

app_name = 'testspecs'

urlpatterns = [
    path('templates/', views.template_list, name='template_list'),
    path('templates/create/', views.create_template, name='create_template'),
    path('templates/<int:template_id>/', views.template_detail, name='template_detail'),
    path('templates/<int:template_id>/edit/', views.edit_template, name='edit_template'),
    path('templates/<int:template_id>/delete/', views.delete_template, name='delete_template'),
    path('templates/<int:template_id>/validate/', views.validate_template, name='validate_template'),
    path('templates/<int:template_id>/add-cell/', views.add_specification_cell, name='add_specification_cell'),
    path('templates/<int:template_id>/cells/<int:cell_id>/edit/', views.edit_specification_cell, name='edit_specification_cell'),
    path('templates/<int:template_id>/cells/<int:cell_id>/delete/', views.delete_specification_cell, name='delete_specification_cell'),
]