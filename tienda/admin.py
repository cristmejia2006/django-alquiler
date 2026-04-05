from django.contrib import admin
from django.db.models import Count
from django.contrib.admin import DateFieldListFilter
from .models import Alquiler, Categoria, Cliente, MetodoPago, Pelicula, AuditoriaEvento, CajaDiaria

# RETO 54: Ver alquileres dentro de la ficha del cliente
class AlquilerInline(admin.TabularInline):
    model = Alquiler
    extra = 0
    fields = ["pelicula", "fecha_alquiler", "estado", "precio"]
    readonly_fields = ["fecha_alquiler"]

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre"]

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    # RETO 51 y 53: Columnas personalizadas y contadores
    list_display = ["nombre", "dni", "email", "telefono", "is_active", "total_alquileres"]
    list_filter = ["is_active"]
    search_fields = ["nombre", "email", "dni"]
    inlines = [AlquilerInline] 
    
    # RETO 58: Necesario para que funcione el buscador en Alquiler
    # (Mantenemos search_fields para que autocomplete_fields lo encuentre)
    def total_alquileres(self, obj):
        return obj.alquileres.count()
    total_alquileres.short_description = "N° Alquileres"

    def get_queryset(self, request):
        # Nota: Aquí filtramos por activos, pero el superusuario podría querer ver todos.
        # Si prefieres ver todos en el admin, quita el .filter(is_active=True)
        return super().get_queryset(request).filter(is_active=True)

    def get_readonly_fields(self, request, obj=None):
        # RETO 55: Seguridad básica
        if obj and not request.user.is_superuser:
            return ["dni"]
        return []

@admin.register(Pelicula)
class PeliculaAdmin(admin.ModelAdmin):
    # RETO 51: Gestión de catálogo
    list_display = ["titulo", "anio", "categoria", "precio_alquiler", "disponible", "stock", "slug"]
    list_filter = ["categoria", "anio", "disponible"]
    # RETO 58: Buscador optimizado
    search_fields = ["titulo"] 
    prepopulated_fields = {"slug": ("titulo",)}

@admin.register(MetodoPago)
class MetodoPagoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre"]

# RETO 52: Acción masiva para el administrador
@admin.action(description="Marcar alquileres seleccionados como PAGADOS")
def marcar_como_pagado_masivo(modeladmin, request, queryset):
    for alquiler in queryset:
        alquiler.marcar_pagado()

@admin.register(Alquiler)
class AlquilerAdmin(admin.ModelAdmin):
    list_display = ["fecha_alquiler", "cliente", "pelicula", "estado", "precio", "fecha_devolucion"]
    # RETO 56: Filtros por fecha (Hoy, Ayer, Últimos 7 días)
    list_filter = ["estado", ("fecha_alquiler", DateFieldListFilter), "fecha_devolucion"]
    search_fields = ["cliente__nombre", "pelicula__titulo"]
    # RETO 58: Autocompletado rápido
    autocomplete_fields = ["cliente", "pelicula"] 
    actions = [marcar_como_pagado_masivo]

    # RETO 57: Bloqueo de edición si ya está pagado (Integridad)
    def get_readonly_fields(self, request, obj=None):
        if obj and obj.estado == 'pagado':
            return ["cliente", "pelicula", "fecha_alquiler", "precio"]
        return []

# --- Modelos de Control (Auditoría y Caja) ---

@admin.register(AuditoriaEvento)
class AuditoriaEventoAdmin(admin.ModelAdmin):
    list_display = ('creado_en', 'usuario', 'accion', 'descripcion')
    list_filter = ('creado_en', 'accion')
    readonly_fields = ('creado_en', 'usuario', 'accion', 'descripcion')

@admin.register(CajaDiaria)
class CajaDiariaAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'cerrada')
    list_filter = ('cerrada',)