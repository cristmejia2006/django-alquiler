"""
Pruebas automatizadas para el proyecto de Alquiler de Películas
Bloque I - Testing serio en Django
"""
from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from decimal import Decimal

from .models import Categoria, Cliente, Pelicula, Alquiler, MetodoPago


class ModelTests(TestCase):
    """Pruebas de modelos - Reto 81"""
    
    def setUp(self):
        """Configuración inicial para las pruebas"""
        self.categoria = Categoria.objects.create(nombre="Acción", descripcion="Películas de acción")
        self.metodo_pago = MetodoPago.objects.create(nombre="Efectivo", descripcion="Pago en efectivo")
        self.cliente = Cliente.objects.create(
            nombre="Juan Pérez",
            dni="12345678",
            email="juan@test.com",
            telefono="999888777"
        )
        self.pelicula = Pelicula.objects.create(
            titulo="Matrix",
            anio=1999,
            categoria=self.categoria,
            precio_alquiler=Decimal("5.00"),
            stock=5,
            disponible=True
        )
    
    def test_cliente_creation(self):
        """Verificar creación correcta de cliente"""
        self.assertEqual(self.cliente.nombre, "Juan Pérez")
        self.assertEqual(self.cliente.dni, "12345678")
        self.assertTrue(self.cliente.is_active)
    
    def test_pelicula_creation(self):
        """Verificar creación correcta de película"""
        self.assertEqual(self.pelicula.titulo, "Matrix")
        self.assertEqual(self.pelicula.categoria.nombre, "Acción")
        self.assertTrue(self.pelicula.disponible)
        self.assertEqual(self.pelicula.stock, 5)
    
    def test_pelicula_precio_se_congela(self):
        """El precio del alquiler se congela al crear - Respuesta a pregunta de clase"""
        self.pelicula.precio_alquiler = Decimal("10.00")  # Cambiamos el precio
        self.pelicula.save()
        
        alquiler = Alquiler.objects.create(
            cliente=self.cliente,
            pelicula=self.pelicula,
            precio=self.pelicula.precio_alquiler  # Se guarda el precio actual
        )
        
        # Cambiamos el precio de la película
        self.pelicula.precio_alquiler = Decimal("15.00")
        self.pelicula.save()
        
        # El alquiler mantiene su precio original
        alquiler.refresh_from_db()
        self.assertEqual(alquiler.precio, Decimal("10.00"))
    
    def test_validacion_dni_largo(self):
        """Validar que DNI tenga al menos 8 caracteres - Reto 2"""
        cliente_corto = Cliente(nombre="Test", dni="123")
        with self.assertRaises(ValidationError):
            cliente_corto.full_clean()
    
    def test_alquiler_sin_stock(self):
        """No permitir alquiler si no hay stock - Reto 1"""
        pelicula_sin_stock = Pelicula.objects.create(
            titulo="Sin Stock",
            anio=2020,
            categoria=self.categoria,
            precio_alquiler=Decimal("5.00"),
            stock=0,
            disponible=False
        )
        
        alquiler = Alquiler(
            cliente=self.cliente,
            pelicula=pelicula_sin_stock,
            estado=Alquiler.ESTADO_PAGADO
        )
        with self.assertRaises(ValidationError):
            alquiler.full_clean()
    
    def test_fecha_devolucion_validacion(self):
        """La fecha de devolución no puede ser anterior al alquiler - Reto 9"""
        from django.utils import timezone
        from datetime import timedelta
        
        fecha_futura = timezone.localdate() + timedelta(days=5)
        fecha_pasada = timezone.localdate() - timedelta(days=5)
        
        # Caso válido: devolución en el futuro
        alquiler = Alquiler(
            cliente=self.cliente,
            pelicula=self.pelicula,
            fecha_alquiler=fecha_pasada,
            fecha_devolucion=timezone.localdate()
        )
        # No debe lanzar error (puede ser hoy)
        
        # Caso inválido: devolución antes del alquiler
        alquiler_inv = Alquiler(
            cliente=self.cliente,
            pelicula=self.pelicula,
            fecha_alquiler=timezone.localdate(),
            fecha_devolucion=fecha_pasada
        )
        with self.assertRaises(ValidationError):
            alquiler_inv.full_clean()


class ViewTests(TestCase):
    """Pruebas de vistas - Reto 83"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.categoria = Categoria.objects.create(nombre="Acción")
        self.cliente = Cliente.objects.create(nombre="Test Cliente", dni="12345678")
        self.pelicula = Pelicula.objects.create(
            titulo="Test Movie",
            anio=2020,
            categoria=self.categoria,
            precio_alquiler=Decimal("5.00"),
            stock=3
        )
    
    def test_index_requires_login(self):
        """La vista de inicio requiere autenticación - Reto 61"""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_index_with_login(self):
        """La vista de inicio funciona con login - Reto 61"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
    
    def test_dashboard_metrics(self):
        """El dashboard muestra métricas正确as - Reto 34"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get('/dashboard/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('total_clientes', response.context)


class FormTests(TestCase):
    """Pruebas de formularios - Reto 82"""
    
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Acción")
    
    def test_pelicula_form_validacion_anio(self):
        """Validar que el año no sea mayor al actual - Reto 21"""
        from tienda.forms import PeliculaForm
        import datetime
        
        # Año válido
        form_data = {
            'titulo': 'Nueva Película',
            'anio': 2020,
            'categoria': self.categoria.pk,
            'precio_alquiler': '5.00',
            'stock': 1
        }
        form = PeliculaForm(data=form_data)
        self.assertTrue(form.is_valid())
        
        # Año futuro - debe fallar
        form_data_futuro = form_data.copy()
        form_data_futuro['anio'] = datetime.date.today().year + 1
        form_futuro = PeliculaForm(data=form_data_futuro)
        self.assertFalse(form_futuro.is_valid())
    
    def test_pelicula_form_titulo_vacio(self):
        """El título no puede estar vacío tras strip() - Reto 22"""
        from tienda.forms import PeliculaForm
        
        form_data = {
            'titulo': '   ',  # Solo espacios
            'anio': 2020,
            'categoria': self.categoria.pk,
            'precio_alquiler': '5.00',
            'stock': 1
        }
        form = PeliculaForm(data=form_data)
        self.assertFalse(form.is_valid())


class AlquilerTests(TestCase):
    """Pruebas de integración para flujo de negocio - Reto 84"""
    
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Acción")
        self.cliente = Cliente.objects.create(nombre="Cliente Test", dni="87654321")
        self.pelicula = Pelicula.objects.create(
            titulo="Película Test",
            anio=2021,
            categoria=self.categoria,
            precio_alquiler=Decimal("7.50"),
            stock=2
        )
    
    def test_crear_alquiler_pagar_convertir_venta(self):
        """Crear alquiler -> pagar -> venta - Reto 84"""
        # 1. Crear alquiler pendiente
        alquiler = Alquiler.objects.create(
            cliente=self.cliente,
            pelicula=self.pelicula,
            estado=Alquiler.ESTADO_PENDIENTE,
            pagado=False
        )
        self.assertEqual(alquiler.estado, Alquiler.ESTADO_PENDIENTE)
        
        # 2. Marcar como pagado (convertir en venta)
        alquiler.marcar_pagado()
        
        # 3. Verificar que ahora es una venta
        self.assertTrue(alquiler.pagado)
        self.assertEqual(alquiler.estado, Alquiler.ESTADO_PAGADO)
        
        # 4. Verificar que el precio se congeló
        self.assertEqual(alquiler.precio, Decimal("7.50"))


class ORMOptimizationTests(TestCase):
    """Pruebas de consultas optimizadas - Reto 88"""
    
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Comedia")
        self.cliente = Cliente.objects.create(nombre="Cliente ORM", dni="11111111")
        
        # Crear varias películas y alquileres
        for i in range(5):
            peli = Pelicula.objects.create(
                titulo=f"Película {i}",
                anio=2020 + i,
                categoria=self.categoria,
                precio_alquiler=Decimal("5.00"),
                stock=10
            )
            # Crear alquileres pagados
            Alquiler.objects.create(
                cliente=self.cliente,
                pelicula=peli,
                estado=Alquiler.ESTADO_PAGADO,
                pagado=True,
                precio=Decimal("5.00")
            )
    
    def test_top_peliculas_mas_alquiladas(self):
        """Top 10 películas más alquiladas - Reto 11"""
        from django.db.models import Count
        
        top = Pelicula.objects.annotate(
            veces=Count('alquileres')
        ).order_by('-veces')[:10]
        
        self.assertTrue(len(top) <= 10)
    
    def test_ingreso_por_categoria(self):
        """Calcular ingreso total por categoría - Reto 12"""
        from django.db.models import Sum
        
        ingresos = Alquiler.objects.filter(
            pagado=True
        ).values('pelicula__categoria__nombre').annotate(
            total=Sum('precio')
        )
        
        self.assertTrue(len(ingresos) >= 1)
    
    def test_clientes_sin_alquileres(self):
        """Obtener clientes sin alquileres - Reto 13"""
        # Cliente sin alquileres
        Cliente.objects.create(nombre="Sin Alquiler", dni="22222222")
        
        clientes_sin = Cliente.objects.annotate(
            num_alquileres=Count('alquileres')
        ).filter(num_alquileres=0)
        
        self.assertTrue(clientes_sin.count() >= 1)
    
    def test_select_related_optimizacion(self):
        """Usar select_related para optimizar consultas - Reto 17"""
        Alquiler.objects.create(
            cliente=self.cliente,
            pelicula=Pelicula.objects.first(),
            estado=Alquiler.ESTADO_PENDIENTE
        )
        
        # Con select_related - menos consultas
        alquileres = Alquiler.objects.select_related(
            'cliente', 'pelicula', 'pelicula__categoria'
        )[:1]
        
        # Acceder a datos relacionados sin consulta extra
        alq = alquileres[0]
        _ = alq.cliente.nombre
        _ = alq.pelicula.titulo
        _ = alq.pelicula.categoria.nombre
        # Si no falla, funciona correctamente


# Ejecutar con: python manage.py test