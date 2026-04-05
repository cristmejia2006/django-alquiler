"""
Vistas del proyecto de Alquiler de Películas
Implementación completa de los Bloques D, E, G
"""
import datetime
import random
from decimal import Decimal

from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Sum, Avg, Q
from django.http import HttpRequest, HttpResponse
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, DetailView, FormView, UpdateView

from .forms import (
    AlquilerBuscarForm,
    AlquilerCreateForm,
    ActualizarPrecioCategoriaForm,
    CobroMasivoForm,
    ImportarClientesCSVForm,
    MarcarPagadoForm,
    SimularVentasForm,
    CategoriaForm,
    ClienteForm,
    PeliculaForm,
)
from .models import Alquiler, AuditoriaEvento, CajaDiaria, Categoria, Cliente, MetodoPago, Pelicula


# ========================
# MIXINS PERSONALIZADOS
# ========================

class LoginRequiredMixinCustom(LoginRequiredMixin):
    """Reto 61: Mixin para requerir autenticación"""
    login_url = "/accounts/login/"
    redirect_field_name = "next"


class PagingOrderingMixin:
    """Reto 32: Mixin reusable para paginación + ordenamiento"""
    paginate_by = 20
    
    def get_ordering(self):
        ordering = self.request.GET.get("order_by")
        if ordering:
            return ordering
        return super().get_ordering()


# ========================
# VISTAS GENERALES
# ========================

@login_required(login_url='/accounts/login/')
def index(request: HttpRequest) -> HttpResponse:
    """Reto 34, 48: Vista de inicio con métricas cacheadas"""
    # Intentar obtener del cache (simulado)
    # En producción: cache.get('index_metrics')
    
    total_peliculas = Pelicula.objects.count()
    total_clientes = Cliente.objects.count()
    alquileres_pendientes = Alquiler.objects.filter(pagado=False).count()
    ingresos = (
        Alquiler.objects.filter(pagado=True)
        .aggregate(total=Sum("precio"))
        .get("total")
        or 0
    )

    return render(
        request,
        "tienda/index.html",
        {
            "total_peliculas": total_peliculas,
            "total_clientes": total_clientes,
            "alquileres_pendientes": alquileres_pendientes,
            "ingresos": ingresos,
        },
    )


class DashboardView(LoginRequiredMixinCustom, TemplateView):
    """Reto 34: Dashboard con KPIs"""
    template_name = "tienda/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["total_clientes"] = Cliente.objects.filter(is_active=True).count()
        ctx["total_peliculas"] = Pelicula.objects.filter(is_active=True).count()
        ctx["alquileres_pendientes"] = Alquiler.objects.filter(estado=Alquiler.ESTADO_PENDIENTE).count()
        ctx["ingresos"] = Alquiler.objects.filter(pagado=True).aggregate(total=Sum("precio"))["total"] or 0
        ctx["caja_actual"] = CajaDiaria.objects.filter(fecha=timezone.localdate()).first()
        return ctx


# ========================
# CRUD CATEGORÍAS
# ========================

class CategoriaListView(LoginRequiredMixinCustom, PagingOrderingMixin, ListView):
    """Lista de categorías"""
    model = Categoria
    template_name = "tienda/categoria_list.html"
    context_object_name = "categorias"


class CategoriaCreateView(LoginRequiredMixinCustom, CreateView):
    """Crear categoría"""
    model = Categoria
    form_class = CategoriaForm
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("tienda:categoria_list")

    def form_valid(self, form):
        messages.success(self.request, "Categoría creada exitosamente.")
        # Reto 73: Registrar en auditoría
        AuditoriaEvento.objects.create(
            usuario=self.request.user.username, 
            accion="categoria_crear", 
            descripcion=form.cleaned_data.get("nombre", "")
        )
        return super().form_valid(form)


class CategoriaUpdateView(LoginRequiredMixinCustom, UpdateView):
    """Actualizar categoría"""
    model = Categoria
    form_class = CategoriaForm
    template_name = "tienda/categoria_form.html"
    success_url = reverse_lazy("tienda:categoria_list")

    def form_valid(self, form):
        messages.success(self.request, "Categoría actualizada exitosamente.")
        AuditoriaEvento.objects.create(
            usuario=self.request.user.username, 
            accion="categoria_actualizar", 
            descripcion=form.cleaned_data.get("nombre", "")
        )
        return super().form_valid(form)


class CategoriaDeleteView(LoginRequiredMixinCustom, DeleteView):
    """Eliminar categoría"""
    model = Categoria
    template_name = "tienda/categoria_confirm_delete.html"
    success_url = reverse_lazy("tienda:categoria_list")

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        messages.success(request, f"Categoría '{obj.nombre}' eliminada.")
        AuditoriaEvento.objects.create(usuario=request.user.username, accion="categoria_eliminar", descripcion=obj.nombre)
        return super().delete(request, *args, **kwargs)


# ========================
# CRUD CLIENTES - Including DetailView and Restoration
# ========================

class ClienteListView(LoginRequiredMixinCustom, PagingOrderingMixin, ListView):
    """Lista de clientes"""
    model = Cliente
    template_name = "tienda/cliente_list.html"
    context_object_name = "clientes"


class ClienteDetailView(LoginRequiredMixinCustom, DetailView):
    """Reto 33: DetailView de cliente con historial de alquileres"""
    model = Cliente
    template_name = "tienda/cliente_detail.html"
    context_object_name = "cliente"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["historial_alquileres"] = self.object.alquileres.select_related("pelicula", "pelicula__categoria")
        return ctx


class ClienteCreateView(LoginRequiredMixinCustom, CreateView):
    """Crear cliente"""
    model = Cliente
    form_class = ClienteForm
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("tienda:cliente_list")


class ClienteUpdateView(LoginRequiredMixinCustom, UpdateView):
    """Actualizar cliente"""
    model = Cliente
    form_class = ClienteForm
    template_name = "tienda/cliente_form.html"
    success_url = reverse_lazy("tienda:cliente_list")


class ClienteDeleteView(LoginRequiredMixinCustom, DeleteView):
    """Reto 38: Borrado lógico de cliente"""
    model = Cliente
    template_name = "tienda/cliente_confirm_delete.html"
    success_url = reverse_lazy("tienda:cliente_list")

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.is_active = False
        obj.save(update_fields=["is_active"])
        messages.warning(request, f"Cliente {obj.nombre} desactivado.")
        return redirect(self.success_url)


class RestaurarClienteView(LoginRequiredMixinCustom, View):
    """Reto 39: Restaurar cliente borrado lógicamente"""
    def post(self, request, pk):
        cliente = get_object_or_404(Cliente, pk=pk)
        cliente.is_active = True
        cliente.save(update_fields=["is_active"])
        messages.success(request, f"Cliente {cliente.nombre} restaurado.")
        return redirect("tienda:cliente_list")


# ========================
# CRUD PELÍCULAS - Including DetailView
# ========================

class PeliculaListView(LoginRequiredMixinCustom, PagingOrderingMixin, ListView):
    """Lista de películas"""
    model = Pelicula
    template_name = "tienda/pelicula_list.html"
    context_object_name = "peliculas"


class PeliculaDetailView(LoginRequiredMixinCustom, DetailView):
    """Reto 33: DetailView de película con métricas"""
    model = Pelicula
    template_name = "tienda/pelicula_detail.html"
    context_object_name = "pelicula"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["veces_alquilada"] = self.object.alquileres.count()
        ctx["clientes_distintos"] = self.object.alquileres.values("cliente").distinct().count()
        return ctx


class PeliculaCreateView(LoginRequiredMixinCustom, CreateView):
    """Crear película"""
    model = Pelicula
    form_class = PeliculaForm
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("tienda:pelicula_list")


class PeliculaUpdateView(LoginRequiredMixinCustom, UpdateView):
    """Actualizar película"""
    model = Pelicula
    form_class = PeliculaForm
    template_name = "tienda/pelicula_form.html"
    success_url = reverse_lazy("tienda:pelicula_list")


class PeliculaDeleteView(LoginRequiredMixinCustom, DeleteView):
    """Reto 38: Borrado lógico de película"""
    model = Pelicula
    template_name = "tienda/pelicula_confirm_delete.html"
    success_url = reverse_lazy("tienda:pelicula_list")

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.is_active = False
        obj.save(update_fields=["is_active"])
        return redirect(self.success_url)


class RestaurarPeliculaView(LoginRequiredMixinCustom, View):
    """Reto 39: Restaurar película borrada lógicamente"""
    def post(self, request, pk):
        pelicula = get_object_or_404(Pelicula, pk=pk)
        pelicula.is_active = True
        pelicula.save(update_fields=["is_active"])
        return redirect("tienda:pelicula_list")


# ========================
# GESTIÓN DE ALQUILERES Y VENTAS
# ========================

class AlquilerCreateView(LoginRequiredMixinCustom, CreateView):
    """Crear alquiler"""
    model = Alquiler
    form_class = AlquilerCreateForm
    template_name = "tienda/alquiler_form.html"
    success_url = reverse_lazy("tienda:alquiler_list")

    def form_valid(self, form):
        try:
            with transaction.atomic():
                response = super().form_valid(form)
                messages.success(self.request, "Alquiler creado exitosamente.")
                return response
        except ValidationError as e:
            form.add_error(None, e.message_dict if hasattr(e, 'message_dict') else e.messages)
            return self.form_invalid(form)


class AlquilerListView(LoginRequiredMixinCustom, PagingOrderingMixin, ListView):
    """Lista de alquileres con filtros"""
    model = Alquiler
    template_name = "tienda/alquiler_list.html"
    context_object_name = "alquileres"

    def get_queryset(self):
        # Reto 17: Usar select_related para optimizar consultas
        qs = super().get_queryset().select_related("cliente", "pelicula", "pelicula__categoria")
        pagado = self.request.GET.get("pagado")
        if pagado == "1":
            qs = qs.filter(pagado=True)
        elif pagado == "0":
            qs = qs.filter(pagado=False)
        # Filtrar por estado
        estado = self.request.GET.get("estado")
        if estado:
            qs = qs.filter(estado=estado)
        return qs


class MarcarPagadoView(LoginRequiredMixinCustom, View):
    """Marcar alquiler como pagado"""
    template_name = "tienda/marcar_pagado.html"

    def get(self, request: HttpRequest, pk: int) -> HttpResponse:
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm()
        return render(request, self.template_name, {"alquiler": alquiler, "form": form})

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        alquiler = get_object_or_404(Alquiler, pk=pk)
        form = MarcarPagadoForm(request.POST)
        if form.is_valid():
            if alquiler.estado == Alquiler.ESTADO_PAGADO:
                messages.warning(request, "El alquiler ya está marcado como pagado.")
                return redirect("tienda:alquiler_list")
            try:
                alquiler.marcar_pagado(fecha_devolucion=form.cleaned_data.get("fecha_devolucion"))
                messages.success(request, "Alquiler marcado como pagado.")
                return redirect("tienda:alquiler_list")
            except ValidationError as e:
                form.add_error(None, e.message_dict if hasattr(e, 'message_dict') else e.messages)
        return render(request, self.template_name, {"alquiler": alquiler, "form": form})


@login_required(login_url='/accounts/login/')
def devolver_alquiler(request: HttpRequest, pk: int) -> HttpResponse:
    """Devolver película y marcar como pagado"""
    alquiler = get_object_or_404(Alquiler, pk=pk)
    if alquiler.estado != Alquiler.ESTADO_PAGADO and alquiler.estado != Alquiler.ESTADO_ANULADO:
        alquiler.fecha_devolucion = timezone.localdate()
        alquiler.estado = Alquiler.ESTADO_PAGADO
        alquiler.pagado = True
        if alquiler.fecha_pago is None:
            alquiler.fecha_pago = timezone.localdate()
        alquiler.save() 
        messages.success(request, f"Película '{alquiler.pelicula.titulo}' devuelta al inventario.")
    else:
        messages.info(request, "Este alquiler ya no requiere devolución.")
    return redirect("tienda:alquiler_list")


class VentasListView(LoginRequiredMixinCustom, PagingOrderingMixin, ListView):
    """Lista de ventas (alquileres pagados) con filtro por categoría"""
    model = Alquiler
    template_name = "tienda/ventas_list.html"
    context_object_name = "ventas"

    def get_queryset(self):
        qs = Alquiler.objects.filter(pagado=True).select_related("cliente", "pelicula", "pelicula__categoria").order_by("-fecha_alquiler")
        categoria_id = self.request.GET.get("categoria")
        if categoria_id:
            qs = qs.filter(pelicula__categoria_id=categoria_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["total_ingresos"] = self.get_queryset().aggregate(total=Sum("precio")).get("total") or 0
        ctx["categorias"] = Categoria.objects.all()
        return ctx


# ========================
# CAJA Y AUDITORÍA
# ========================

class CerrarCajaView(LoginRequiredMixinCustom, View):
    """Reto 40: Cerrar caja diaria"""
    def post(self, request):
        caja, _ = CajaDiaria.objects.get_or_create(fecha=timezone.localdate())
        caja.cerrar()
        messages.success(request, "Caja cerrada correctamente.")
        return redirect("tienda:dashboard")


class AbrirCajaView(LoginRequiredMixinCustom, View):
    """Abrir caja"""
    def post(self, request):
        caja, _ = CajaDiaria.objects.get_or_create(fecha=timezone.localdate())
        caja.cerrada = False
        caja.save()
        messages.success(request, "Caja abierta para el día de hoy.")
        return redirect("tienda:dashboard")


class AuditoriaListView(LoginRequiredMixinCustom, ListView):
    """Lista de eventos de auditoría"""
    model = AuditoriaEvento
    template_name = "tienda/auditoria_list.html"
    context_object_name = "eventos"
    paginate_by = 30


# ========================
# PROCESOS ESPECIALES
# ========================

class SimularVentasFormView(LoginRequiredMixinCustom, FormView):
    """Reto 35: FormView para simulación de ventas con resumen"""
    template_name = "tienda/simular_ventas.html"
    form_class = SimularVentasForm
    success_url = reverse_lazy("tienda:ventas_list")

    def form_valid(self, form):
        numero = form.cleaned_data["numero_ventas"]
        desde = form.cleaned_data["desde"]
        hasta = form.cleaned_data["hasta"]
        clientes = list(Cliente.objects.all())
        peliculas = list(Pelicula.objects.filter(is_active=True, stock__gt=0))

        if not clientes or not peliculas:
            messages.error(self.request, "Faltan clientes o películas con stock para simular.")
            return self.form_invalid(form)

        creados = 0
        delta = (hasta - desde).days
        for _ in range(numero):
            c = random.choice(clientes)
            p = random.choice(peliculas)
            f_alq = desde + datetime.timedelta(days=random.randint(0, max(delta, 0)))
            if p.stock > 0:
                Alquiler.objects.create(
                    cliente=c, pelicula=p, fecha_alquiler=f_alq,
                    estado=Alquiler.ESTADO_PAGADO, pagado=True,
                    fecha_pago=f_alq, precio=p.precio_alquiler
                )
                creados += 1
                p.refresh_from_db() 
        messages.success(self.request, f"Simulación completada: {creados} ventas.")
        return super().form_valid(form)


class ReporteORMView(LoginRequiredMixinCustom, View):
    """Reto 11-20: Reportes con ORM avanzado"""
    template_name = "tienda/reporte_orm.html"

    def get(self, request: HttpRequest) -> HttpResponse:
        today = timezone.localdate()
        ctx = {
            "top_peliculas": Pelicula.objects.annotate(veces=Count("alquileres")).order_by("-veces")[:10],
            "ingreso_por_categoria": Alquiler.objects.filter(pagado=True).values("pelicula__categoria__nombre").annotate(total=Sum("precio")),
            "ticket_promedio": Alquiler.objects.filter(pagado=True).aggregate(promedio=Avg("precio"))["promedio"] or 0,
            "alquileres_vencidos": Alquiler.objects.filter(estado=Alquiler.ESTADO_PENDIENTE, fecha_alquiler__lt=today),
        }
        return render(request, self.template_name, ctx)


@login_required(login_url='/accounts/login/')
def importar_clientes_csv(request: HttpRequest) -> HttpResponse:
    """Reto 28: Importar clientes desde CSV"""
    form = ImportarClientesCSVForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        csv_file = form.cleaned_data["csv_file"]
        data = csv_file.read().decode("utf-8").splitlines()
        for line in data:
            parts = [p.strip() for p in line.split(",")]
            if len(parts) >= 4:
                nombre, email, telefono, dni = parts[:4]
                Cliente.objects.get_or_create(dni=dni, defaults={"nombre": nombre, "email": email, "telefono": telefono})
        messages.success(request, "Proceso de importación finalizado.")
        return redirect("tienda:cliente_list")
    return render(request, "tienda/importar_clientes_csv.html", {"form": form})


@login_required(login_url='/accounts/login/')
def actualizar_precio_categoria(request: HttpRequest) -> HttpResponse:
    """Reto 29: Actualizar precios por categoría"""
    form = ActualizarPrecioCategoriaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cat = form.cleaned_data["categoria"]
        porc = form.cleaned_data["porcentaje"]
        peliculas = Pelicula.objects.filter(categoria=cat)
        for p in peliculas:
            p.precio_alquiler = (p.precio_alquiler * (1 + porc / 100)).quantize(Decimal("0.01"))
            p.save(update_fields=["precio_alquiler"])
        messages.success(request, f"Precios actualizados para {cat.nombre}.")
        return redirect("tienda:pelicula_list")
    return render(request, "tienda/actualizar_precio_categoria.html", {"form": form})


# ========================
# BÚSQUEDA Y COBRO MASIVO
# ========================

@login_required(login_url='/accounts/login/')
def buscar_alquileres(request: HttpRequest) -> HttpResponse:
    """Reto 26: Búsqueda avanzada de alquileres"""
    form = AlquilerBuscarForm(request.GET or None)
    resultados = Alquiler.objects.all().select_related('cliente', 'pelicula')
    
    if form.is_valid():
        if form.cleaned_data['cliente']:
            resultados = resultados.filter(cliente=form.cleaned_data['cliente'])
        if form.cleaned_data['pelicula']:
            resultados = resultados.filter(pelicula=form.cleaned_data['pelicula'])
        if form.cleaned_data['estado']:
            resultados = resultados.filter(estado=form.cleaned_data['estado'])
        if form.cleaned_data['fecha_desde']:
            resultados = resultados.filter(fecha_alquiler__gte=form.cleaned_data['fecha_desde'])
        if form.cleaned_data['fecha_hasta']:
            resultados = resultados.filter(fecha_alquiler__lte=form.cleaned_data['fecha_hasta'])
            
    return render(request, "tienda/alquiler_buscar.html", {"form": form, "resultados": resultados})


@login_required(login_url='/accounts/login/')
def cobro_masivo(request: HttpRequest) -> HttpResponse:
    """Reto 27: Cobro masivo de alquileres"""
    form = CobroMasivoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        ids = form.cleaned_data['alquiler_ids']
        actualizados = 0
        with transaction.atomic():
            for alq_id in ids:
                alquiler = Alquiler.objects.filter(pk=alq_id, pagado=False).first()
                if alquiler:
                    alquiler.marcar_pagado()
                    actualizados += 1
        messages.success(request, f"Se procesaron {actualizados} cobros exitosamente.")
        return redirect("tienda:alquiler_list")
    return render(request, "tienda/cobro_masivo.html", {"form": form})