"""
URLs del proyecto de Alquiler de Películas
Implementación completa - Bloque E
"""
from django.urls import path
from . import views

app_name = 'tienda'

urlpatterns = [
    # ========================
    # VISTAS GENERALES
    # ========================
    path('', views.index, name='index'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    
    # ========================
    # CATEGORÍAS
    # ========================
    path("categorias/", views.CategoriaListView.as_view(), name="categoria_list"),
    path("categorias/nueva/", views.CategoriaCreateView.as_view(), name="categoria_create"),
    path("categorias/<int:pk>/editar/", views.CategoriaUpdateView.as_view(), name="categoria_update"),
    path("categorias/<int:pk>/eliminar/", views.CategoriaDeleteView.as_view(), name="categoria_delete"),
    
    # ========================
    # PELÍCULAS
    # ========================
    path("peliculas/", views.PeliculaListView.as_view(), name="pelicula_list"),
    path("peliculas/nueva/", views.PeliculaCreateView.as_view(), name="pelicula_create"),
    path("peliculas/<int:pk>/", views.PeliculaDetailView.as_view(), name="pelicula_detail"),
    path("peliculas/<int:pk>/editar/", views.PeliculaUpdateView.as_view(), name="pelicula_update"),
    path("peliculas/<int:pk>/eliminar/", views.PeliculaDeleteView.as_view(), name="pelicula_delete"),
    path("peliculas/<int:pk>/restaurar/", views.RestaurarPeliculaView.as_view(), name="pelicula_restaurar"),
    path("peliculas/actualizar-precio/", views.actualizar_precio_categoria, name="actualizar_precio_categoria"),
    
    # ========================
    # CLIENTES
    # ========================
    path("clientes/", views.ClienteListView.as_view(), name="cliente_list"),
    path("clientes/nuevo/", views.ClienteCreateView.as_view(), name="cliente_create"),
    path("clientes/<int:pk>/", views.ClienteDetailView.as_view(), name="cliente_detail"),
    path("clientes/<int:pk>/editar/", views.ClienteUpdateView.as_view(), name="cliente_update"),
    path("clientes/<int:pk>/eliminar/", views.ClienteDeleteView.as_view(), name="cliente_delete"),
    path("clientes/<int:pk>/restaurar/", views.RestaurarClienteView.as_view(), name="cliente_restaurar"),
    path("clientes/importar-csv/", views.importar_clientes_csv, name="importar_clientes_csv"),
    
    # ========================
    # ALQUILERES
    # ========================
    path("alquileres/", views.AlquilerListView.as_view(), name="alquiler_list"),
    path("alquileres/nuevo/", views.AlquilerCreateView.as_view(), name="alquiler_create"),
    path("alquileres/buscar/", views.buscar_alquileres, name="alquiler_buscar"),
    path("alquileres/cobro-masivo/", views.cobro_masivo, name="cobro_masivo"),
    path("alquileres/<int:pk>/marcar-pagado/", views.MarcarPagadoView.as_view(), name="alquiler_marcar_pagado"),
    path("alquileres/<int:pk>/devolver/", views.devolver_alquiler, name="alquiler_devolver"),
    
    # ========================
    # VENTAS
    # ========================
    path("ventas/", views.VentasListView.as_view(), name="ventas_list"),
    path("ventas/simular/", views.SimularVentasFormView.as_view(), name="ventas_simular"),
    path("reportes/", views.ReporteORMView.as_view(), name="reporte_orm"),
    
    # ========================
    # CAJA Y AUDITORÍA
    # ========================
    path("caja/cerrar/", views.CerrarCajaView.as_view(), name="cerrar_caja"),
    path("caja/abrir/", views.AbrirCajaView.as_view(), name="abrir_caja"),
    path("auditoria/", views.AuditoriaListView.as_view(), name="auditoria_list"),
]