"""
Modelos del proyecto de Alquiler de Películas
Implementación completa de los 100 retos de Django
"""
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils import timezone
from django.utils.text import slugify


class Categoria(models.Model):
    """Modelo de Categoría - Agrupa películas"""
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Cliente(models.Model):
    """Modelo de Cliente - Reto 2: DNI único con validación de longitud"""
    nombre = models.CharField(max_length=120)
    dni = models.CharField(max_length=12, unique=True, blank=True, null=True)
    email = models.EmailField(blank=True, null=True, unique=True)
    telefono = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)  # Reto 38: Borrado lógico

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre

    def clean(self):
        """Reto 2: Validar que DNI tenga al menos 8 caracteres"""
        if self.dni and len(self.dni.strip()) < 8:
            raise ValidationError({'dni': 'DNI debe tener al menos 8 caracteres.'})


class Pelicula(models.Model):
    """Modelo de Película - Retos 1, 3, 6, 7, 8"""
    titulo = models.CharField(max_length=200)
    slug = models.SlugField(max_length=255, unique=True, blank=True, null=True)  # Reto 3
    disponible = models.BooleanField(default=True)  # Reto 1
    stock = models.PositiveIntegerField(default=1)  # Reto 1
    is_active = models.BooleanField(default=True)  # Reto 38: Borrado lógico
    duracion_minutos = models.PositiveIntegerField(default=90, validators=[MinValueValidator(1)])  # Reto 6
    pais_origen = models.CharField(max_length=80, blank=True)  # Reto 7
    director = models.CharField(max_length=120, blank=True, help_text="Director de la película")
    anio = models.PositiveIntegerField(validators=[MinValueValidator(1900)], verbose_name="Año")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="peliculas")
    precio_alquiler = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])

    class Meta:
        ordering = ["titulo", "anio"]
        unique_together = [("titulo", "anio")]

    def __str__(self) -> str:
        return f"{self.titulo} ({self.anio})"

    def save(self, *args, **kwargs):
        """Reto 3: Auto-generar slug desde el título"""
        if not self.slug and self.titulo:
            base_slug = slugify(self.titulo)
            slug = base_slug
            counter = 1
            while Pelicula.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        
        # Reto 1: Actualiza disponibilidad automática según stock
        self.disponible = self.stock > 0
        super().save(*args, **kwargs)


class MetodoPago(models.Model):
    """Modelo de Método de Pago - Reto 5"""
    nombre = models.CharField(max_length=64)
    descripcion = models.CharField(max_length=128, blank=True)

    def __str__(self) -> str:
        return self.nombre


class Alquiler(models.Model):
    """Modelo de Alquiler - Retos 4, 5, 9, 10"""
    ESTADO_PENDIENTE = 'pendiente'
    ESTADO_PAGADO = 'pagado'
    ESTADO_ANULADO = 'anulado'

    ESTADO_CHOICES = [
        (ESTADO_PENDIENTE, 'Pendiente'),
        (ESTADO_PAGADO, 'Pagado'),
        (ESTADO_ANULADO, 'Anulado'),
    ]

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="alquileres")
    pelicula = models.ForeignKey(Pelicula, on_delete=models.PROTECT, related_name="alquileres")
    metodo_pago = models.ForeignKey(MetodoPago, on_delete=models.SET_NULL, null=True, blank=True)  # Reto 5
    fecha_alquiler = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField(blank=True, null=True)
    fecha_pago = models.DateField(blank=True, null=True)  # Reto 4
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default=ESTADO_PENDIENTE)  # Reto 4
    pagado = models.BooleanField(default=False)
    precio = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)

    class Meta:
        ordering = ["-fecha_alquiler", "-id"]
        # Reto 10: UniqueConstraint para impedir alquiler duplicado
        constraints = [
            models.UniqueConstraint(fields=["cliente", "pelicula", "fecha_alquiler"], name="unico_alquiler_por_dia"),
        ]

    def __str__(self) -> str:
        return f"Alquiler: {self.pelicula} - {self.cliente}"

    def clean(self):
        """Reto 1, 9, 10: Validaciones"""
        if self.pelicula:
            en_bd = None
            if self.pk:
                try:
                    en_bd = Alquiler.objects.get(pk=self.pk)
                except Alquiler.DoesNotExist:
                    en_bd = None

            # Validar stock si se intenta pasar a pagado
            if self.estado == self.ESTADO_PAGADO and (not en_bd or en_bd.estado != self.ESTADO_PAGADO):
                if self.pelicula.stock <= 0:
                    raise ValidationError("No hay stock suficiente para la película seleccionada.")

        # Reto 9: Validar fecha_devolucion >= fecha_alquiler
        if self.fecha_devolucion and self.fecha_alquiler and self.fecha_devolucion < self.fecha_alquiler:
            raise ValidationError({"fecha_devolucion": "La fecha de devolución no puede ser anterior a la fecha de alquiler."})

    def marcar_pagado(self, fecha_devolucion=None) -> None:
        """Marca el alquiler como pagado y registra la devolución"""
        if fecha_devolucion is None:
            fecha_devolucion = timezone.localdate()

        self.pagado = True
        self.estado = self.ESTADO_PAGADO
        self.fecha_pago = self.fecha_pago or timezone.localdate()
        self.fecha_devolucion = fecha_devolucion
        self.save()

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.precio is None and self.pelicula:
            self.precio = self.pelicula.precio_alquiler

        if self.estado == self.ESTADO_PAGADO:
            self.pagado = True
            if self.fecha_pago is None:
                self.fecha_pago = timezone.localdate()

        # Reto 71, 72: Lógica de actualización de Stock con transaction.atomic
        old_instance = Alquiler.objects.filter(pk=self.pk).first() if self.pk else None

        with transaction.atomic():
            # Si es nuevo PAGADO o cambia a PAGADO: Restar stock
            if self.estado == self.ESTADO_PAGADO and (not old_instance or old_instance.estado != self.ESTADO_PAGADO):
                if self.pelicula.stock > 0:
                    self.pelicula.stock -= 1
                    self.pelicula.save(update_fields=['stock', 'disponible'])
            
            # Reto 72: Si se ANULA y antes estaba PAGADO: Devolver stock
            elif self.estado == self.ESTADO_ANULADO and (old_instance and old_instance.estado == self.ESTADO_PAGADO):
                self.pelicula.stock += 1
                self.pelicula.save(update_fields=['stock', 'disponible'])

            super().save(*args, **kwargs)


class AuditoriaEvento(models.Model):
    """Modelo de Auditoría - Reto 73, 74, 79"""
    usuario = models.CharField(max_length=150)
    accion = models.CharField(max_length=80)
    descripcion = models.CharField(max_length=255, blank=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"[{self.creado_en}] {self.usuario} - {self.accion}"


class CajaDiaria(models.Model):
    """Modelo de Caja Diaria - Reto 40"""
    fecha = models.DateField(unique=True)
    cerrada = models.BooleanField(default=False)

    def __str__(self):
        return f"Caja {self.fecha} - {'cerrada' if self.cerrada else 'abierta'}"

    class Meta:
        ordering = ["-fecha"]

    def cerrar(self):
        """Reto 40: Cerrar caja diaria"""
        self.cerrada = True
        self.save(update_fields=["cerrada"])

    def clean(self):
        if self.fecha > timezone.localdate():
            raise ValidationError("La fecha de caja no puede ser futura.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)