"""
Formularios del proyecto de Alquiler de Películas
Implementación completa de los Bloques C y G
"""
from __future__ import annotations

import datetime
from decimal import Decimal

from django import forms
from django.conf import settings
from django.utils import timezone

from .models import Alquiler, Categoria, Cliente, Pelicula


# ========================
# FORMULARIOS DE CATEGORÍA
# ========================

class CategoriaForm(forms.ModelForm):
    """Formulario de Categoría"""
    class Meta:
        model = Categoria
        fields = ["nombre", "descripcion"]


# ========================
# FORMULARIOS DE CLIENTE
# ========================

class ClienteForm(forms.ModelForm):
    """Formulario de Cliente"""
    class Meta:
        model = Cliente
        fields = ["nombre", "dni", "email", "telefono"]

    def clean_dni(self):
        """Reto 2: Validar longitud mínima de DNI"""
        dni = self.cleaned_data.get("dni", "")
        if dni and len(dni.strip()) < 8:
            raise forms.ValidationError("El DNI debe tener al menos 8 caracteres.")
        return dni.strip() if dni else None


# ========================
# FORMULARIOS DE PELÍCULA
# ========================

class PeliculaForm(forms.ModelForm):
    """Reto 21, 22, 23: Formulario de Película con validaciones"""
    class Meta:
        model = Pelicula
        fields = ["titulo", "anio", "categoria", "precio_alquiler", "disponible", "stock", "duracion_minutos", "pais_origen", "director"]
        help_texts = {
            "titulo": "Ingrese un título descriptivo.",
            "anio": "Año de estreno (>= 1900 y <= actual).",
            "precio_alquiler": f"Precio en soles (mínimo {settings.MIN_PRECIO_ALQUILER}).",
            "disponible": "Indica si la película está disponible para alquilar.",
            "stock": "Cantidad de copias disponibles.",
            "duracion_minutos": "Duración en minutos (mínimo 1).",
            "pais_origen": "País de origen de la película.",
            "director": "Nombre del director.",
        }

    def clean_titulo(self):
        """Reto 22: Validar que el título no sea vacío tras strip()"""
        titulo = self.cleaned_data.get("titulo", "")
        titulo = titulo.strip()
        if not titulo:
            raise forms.ValidationError("El título no puede estar vacío.")
        return titulo

    def clean_anio(self):
        """Reto 21: Validar que el año no sea mayor al actual"""
        anio = self.cleaned_data.get("anio")
        current_year = datetime.date.today().year
        if anio and anio > current_year:
            raise forms.ValidationError("El año no puede ser mayor al año actual.")
        return anio

    def clean_precio_alquiler(self):
        """Reto 23: Validar precio mínimo configurable"""
        precio = self.cleaned_data.get("precio_alquiler")
        min_precio = getattr(settings, 'MIN_PRECIO_ALQUILER', 1.00)
        if precio is not None and precio < min_precio:
            raise forms.ValidationError(f"El precio debe ser al menos S/ {min_precio}.")
        return precio

    def clean(self):
        """Reto 24: Mostrar errores globales"""
        cleaned = super().clean()
        if "anio" in cleaned and "precio_alquiler" in cleaned:
            if cleaned.get("anio") and cleaned.get("precio_alquiler") is not None and cleaned["precio_alquiler"] > 1000:
                self.add_error(None, "Verifica alto precio: este formulario espera películas razonables.")
        return cleaned


class PeliculaModelForm(PeliculaForm):
    """Alias para compatibilidad"""
    pass


# ========================
# FORMULARIOS DE ALQUILER
# ========================

class AlquilerCreateForm(forms.ModelForm):
    """Reto 1, 10: Formulario de Alquiler con validaciones de stock"""
    class Meta:
        model = Alquiler
        fields = ["cliente", "pelicula"]

    def __init__(self, *args, **kwargs):
        """Reto 1: Filtrar solo películas con stock"""
        super().__init__(*args, **kwargs)
        # Solo mostramos películas activas, con stock y disponibles
        self.fields['pelicula'].queryset = Pelicula.objects.filter(
            is_active=True, 
            stock__gt=0, 
            disponible=True
        )

    def clean(self):
        """Reto 10: Validar alquiler único por día"""
        cleaned_data = super().clean()
        cliente = cleaned_data.get("cliente")
        pelicula = cleaned_data.get("pelicula")

        if cliente and pelicula:
            fecha_alquiler = getattr(self.instance, "fecha_alquiler", None) or timezone.localdate()
            qs = Alquiler.objects.filter(
                cliente=cliente, 
                pelicula=pelicula, 
                fecha_alquiler=fecha_alquiler
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("Alquiler con este Cliente, Pelicula y Fecha alquiler ya existe.")

        return cleaned_data


class AlquilerBuscarForm(forms.Form):
    """Reto 26: Formulario de búsqueda avanzada de alquileres"""
    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.all(), 
        required=False, 
        help_text="Filtrar por cliente"
    )
    pelicula = forms.ModelChoiceField(
        queryset=Pelicula.objects.all(), 
        required=False, 
        help_text="Filtrar por película"
    )
    estado = forms.ChoiceField(
        choices=[
            ("", "Todos"), 
            (Alquiler.ESTADO_PENDIENTE, "Pendiente"), 
            (Alquiler.ESTADO_PAGADO, "Pagado"),
            (Alquiler.ESTADO_ANULADO, "Anulado")
        ], 
        required=False, 
        help_text="Filtrar por estado"
    )
    fecha_desde = forms.DateField(
        required=False, 
        widget=forms.DateInput(attrs={"type": "date"}), 
        help_text="Fecha de alquiler desde"
    )
    fecha_hasta = forms.DateField(
        required=False, 
        widget=forms.DateInput(attrs={"type": "date"}), 
        help_text="Fecha de alquiler hasta"
    )

    def clean(self):
        """Validar rango de fechas"""
        cleaned = super().clean()
        fecha_desde = cleaned.get("fecha_desde")
        fecha_hasta = cleaned.get("fecha_hasta")
        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            raise forms.ValidationError("Fecha desde no puede ser mayor a fecha hasta.")
        return cleaned


class CobroMasivoForm(forms.Form):
    """Reto 27: Formulario de cobro masivo"""
    alquiler_ids = forms.CharField(
        widget=forms.Textarea(attrs={"placeholder": "1,2,3,4"}),
        help_text="Ingrese IDs de alquiler separados por comas.",
    )

    def clean_alquiler_ids(self):
        """Validar que sean números"""
        data = self.cleaned_data["alquiler_ids"]
        ids = [x.strip() for x in data.split(",") if x.strip()]
        if not ids:
            raise forms.ValidationError("Debes informar al menos un ID de alquiler.")
        try:
            ids = [int(x) for x in ids]
        except ValueError:
            raise forms.ValidationError("Solo números enteros separados por coma.")
        return ids


class ImportarClientesCSVForm(forms.Form):
    """Reto 28: Formulario para importar clientes desde CSV"""
    csv_file = forms.FileField(
        help_text="Sube un archivo CSV con columnas nombre,email,telefono,dni"
    )


class ActualizarPrecioCategoriaForm(forms.Form):
    """Reto 29: Formulario para actualizar precios por categoría"""
    categoria = forms.ModelChoiceField(
        queryset=Categoria.objects.all(), 
        required=True, 
        help_text="Selecciona categoría a actualizar"
    )
    porcentaje = forms.DecimalField(
        min_value=-100, 
        max_value=500, 
        decimal_places=2, 
        help_text="Porcentaje de ajuste (e.g. 10 para +10%, -5 para -5%)"
    )


# ========================
# FORMULARIOS DE VENTAS
# ========================

class SimularVentasForm(forms.Form):
    """Formulario de simulación de ventas"""
    numero_ventas = forms.IntegerField(min_value=1, max_value=200, label="Cantidad de ventas a simular")
    desde = forms.DateField(required=False, label="Desde (opcional)", widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, label="Hasta (opcional)", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        """Validar rango de fechas"""
        cleaned = super().clean()
        desde = cleaned.get("desde")
        hasta = cleaned.get("hasta")

        if desde and hasta and desde > hasta:
            raise forms.ValidationError("La fecha 'Desde' no puede ser posterior a 'Hasta'.")

        if not desde and not hasta:
            today = datetime.date.today()
            cleaned["desde"] = today
            cleaned["hasta"] = today

        return cleaned


class MarcarPagadoForm(forms.Form):
    """Formulario para marcar alquiler como pagado"""
    fecha_devolucion = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
        help_text="Fecha en que se devolvió la película (si corresponde).",
    )

    def clean_fecha_devolucion(self):
        """Validar que la fecha de devolución no sea futura"""
        fecha = self.cleaned_data.get("fecha_devolucion")
        if fecha and fecha > datetime.date.today():
            raise forms.ValidationError("La fecha de devolución no puede ser futura.")
        return fecha