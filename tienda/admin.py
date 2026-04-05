"""
Admin del proyecto de Alquiler de Películas
Implementación completa - Bloque F
"""
from django.contrib import admin
from django.db.models import Count
from django.contrib.admin import DateFieldListFilter

from .models import Alquiler, Categoria, Cliente, MetodoPago, Pelicula, AuditoriaEvento, CajaDiaria


# ========================
# INLINES
# ========================

class AlquilerInline(admin.TabularInline):
    """Reto 54: Ver alquileres dentro de la ficha del cliente"""
    model = Alquiler
    extra = 0
    fields = ["pelicula", "fecha_alquiler", "estado", "precio"]
    readonly_fields = ["fecha_alquiler"]
    can_delete = False


# ========================
# ADMIN DE CATEGORÍAS
# ========================

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre"]


# ========================
# ADMIN DE CLIENTES
# ========================

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    """Reto 51, 53, 54, 55, 58"""
    list_display = ["nombre", "dni", "email", "telefono", "is_active", "total_alquileres"]
    list_filter = ["is_active"]
    search_fields = ["nombre", "email", "dni"]
    inlines = [AlquilerInline]
    
    def total_alquileres(self, obj):
        """Reto 53: Columna calculada"""
        return obj.alquileres.count()
    total_alquileres.short_description = "N° Alquileres"
    
    def get_queryset(self, request):
        """Filtrar clientes activos por defecto"""
        return super().get_queryset(request).filter(is_active=True)
    
    def get_readonly_fields(self, request, obj=None):
        """Reto 55: Solo superusuario puede editar DNI"""
        if obj and not request.user.is_superuser:
            return ["dni"]
        return []


# ========================
# ADMIN DE PELÍCULAS
# ========================

@admin.register(Pelicula)
class PeliculaAdmin(admin.ModelAdmin):
    """Reto 46, 51, 52"""
    list_display = ["titulo", "anio", "categoria", "precio_alquiler", "disponible", "stock", "slug"]
    list_filter = ["categoria", "anio", "disponible"]
    search_fields = ["titulo"]
    prepopulated_fields = {"slug": ("titulo",)}


# ========================
# ADMIN DE MÉTODO DE PAGO
# ========================

@admin.register(MetodoPago)
class MetodoPagoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre"]


# ========================
# ACCIONES PERSONALIZADAS
# ========================

@admin.action(description="Marcar alquileres seleccionados como PAGADOS")
def marcar_como_pagado_masivo(modeladmin, request, queryset):
    """Reto 52: Acción masiva para el administrador"""
    for alquiler in queryset:
        if not alquiler.pagado:
            alquiler.marcar_pagado()


# ========================
# ADMIN DE ALQUILERES
# ========================

@admin.register(Alquiler)
class AlquilerAdmin(admin.ModelAdmin):
    """Reto 51, 52, 56, 57, 58"""
    list_display = ["fecha_alquiler", "cliente", "pelicula", "estado", "precio", "fecha_devolucion"]
    list_filter = [
        "estado", 
        ("fecha_alquiler", DateFieldListFilter),  # Reto 56
        "fecha_devolucion"
    ]
    search_fields = ["cliente__nombre", "pelicula__titulo"]
    autocomplete_fields = ["cliente", "pelicula"]  # Reto 58
    actions = [marcar_como_pagado_masivo]
    
    def get_readonly_fields(self, request, obj=None):
        """Reto 57: Bloquear edición si ya está pagado"""
        if obj and obj.estado == 'pagado':
            return ["cliente", "pelicula", "fecha_alquiler", "precio"]
        return []


# ========================
# ADMIN DE AUDITORÍA
# ========================

@admin.register(AuditoriaEvento)
class AuditoriaEventoAdmin(admin.ModelAdmin):
    list_display = ('creado_en', 'usuario', 'accion', 'descripcion')
    list_filter = ('creado_en', 'accion')
    readonly_fields = ('creado_en', 'usuario', 'accion', 'descripcion')
    search_fields = ['usuario', 'accion']


# ========================
# ADMIN DE CAJA DIARIA
# ========================

@admin.register(CajaDiaria)
class CajaDiariaAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'cerrada')
    list_filter = ('cerrada',)
    readonly_fields = ('fecha',)