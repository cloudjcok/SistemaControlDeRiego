import datetime
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone

from .models import Lectura, Configuracion, EstadoSistema


# ==========================
# DATOS PARA LA GRAFICA
# ==========================
def api_grafica_data(limit=30):
    """
    Devuelve las últimas lecturas en orden cronológico
    para mostrar en la gráfica.
    """
    lecturas = list(
        Lectura.objects.order_by("-fecha_hora")[:limit]
    )

    lecturas.reverse()

    return {
        "labels": [
            timezone.localtime(l.fecha_hora).strftime("%H:%M:%S")
            for l in lecturas
        ],
        "datos_suelo": [
            l.humedad_suelo
            for l in lecturas
        ],
        "datos_agua": [
            l.nivel_agua
            for l in lecturas
        ],
        "datos_temp": [
            l.temperatura
            for l in lecturas
        ],
    }


# ==========================
# ALERTAS
# ==========================
def calcular_alertas(lectura, config, estado):

    alertas = []

    if not estado.arduino_conectado:
        return [{
            "tipo": "critico",
            "icono": "🔴",
            "mensaje": "Arduino desconectado."
        }]

    if estado.sensor_dht_error:
        alertas.append({
            "tipo": "advertencia",
            "icono": "⚠️",
            "mensaje": "Error leyendo el sensor DHT11."
        })

    if estado.sensor_nivel_error:
        alertas.append({
            "tipo": "advertencia",
            "icono": "🟡",
            "mensaje": "Error leyendo el sensor de nivel."
        })

    if lectura:

        if lectura.nivel_agua <= config.umbral_nivel_agua:
            alertas.append({
                "tipo": "critico",
                "icono": "🔴",
                "mensaje": "Nivel de agua muy bajo."
            })

        if lectura.humedad_suelo <= config.umbral_humedad_suelo:
            alertas.append({
                "tipo": "advertencia",
                "icono": "🟢",
                "mensaje": "Suelo muy humedo."
            })

    if not alertas:
        alertas.append({
            "tipo": "ok",
            "icono": "🟢",
            "mensaje": "Sistema funcionando correctamente."
        })

    return alertas


# ==========================
# DASHBOARD
# ==========================
def dashboard(request):

    lectura = Lectura.objects.order_by("-fecha_hora").first()

    config = Configuracion.obtener()
    estado = EstadoSistema.obtener()

    alertas = calcular_alertas(
        lectura,
        config,
        estado
    )

    grafica = api_grafica_data()

    contexto = {
        "lectura": lectura,
        "config": config,
        "estado": estado,
        "alertas": alertas,

        "labels_grafica": grafica["labels"],
        "datos_suelo": grafica["datos_suelo"],
        "datos_agua": grafica["datos_agua"],
        "datos_temp": grafica["datos_temp"],
    }

    return render(
        request,
        "monitoreo/dashboard.html",
        contexto
    )


# ==========================
# API ULTIMA LECTURA
# ==========================
def api_ultima_lectura(request):

    lectura = Lectura.objects.order_by("-fecha_hora").first()

    config = Configuracion.obtener()
    estado = EstadoSistema.obtener()

    alertas = calcular_alertas(
        lectura,
        config,
        estado
    )

    if lectura is None:
        return JsonResponse({
            "hay_datos": False
        })

    return JsonResponse({
        "hay_datos": True,

        "humedad_suelo": lectura.humedad_suelo,
        "nivel_agua": lectura.nivel_agua,
        "temperatura": lectura.temperatura,
        "humedad_ambiente": lectura.humedad_ambiente,
        "bomba_encendida": lectura.bomba_encendida,

        "fecha_hora": timezone.localtime(
            lectura.fecha_hora
        ).strftime("%d/%m/%Y %H:%M:%S"),

        "arduino_conectado": estado.arduino_conectado,
        "alertas": alertas
    })


# ==========================
# API GRAFICA
# ==========================
def api_grafica(request):

    return JsonResponse(
        api_grafica_data()
    )


# ==========================
# HISTORIAL
# ==========================
def historial(request):

    lecturas = Lectura.objects.order_by("-fecha_hora")

    fecha_desde = request.GET.get("desde")
    fecha_hasta = request.GET.get("hasta")

    if fecha_desde:
        try:
            desde = datetime.datetime.strptime(
                fecha_desde,
                "%Y-%m-%d"
            )
            lecturas = lecturas.filter(
                fecha_hora__gte=timezone.make_aware(desde)
            )
        except:
            pass

    if fecha_hasta:
        try:
            hasta = datetime.datetime.strptime(
                fecha_hasta,
                "%Y-%m-%d"
            ) + datetime.timedelta(days=1)

            lecturas = lecturas.filter(
                fecha_hora__lt=timezone.make_aware(hasta)
            )
        except:
            pass

    lecturas = lecturas[:500]

    return render(
        request,
        "monitoreo/historial.html",
        {
            "lecturas": lecturas,
            "fecha_desde": fecha_desde or "",
            "fecha_hasta": fecha_hasta or "",
        }
    )


# ==========================
# CONFIGURACION
# ==========================
def configuracion(request):

    config = Configuracion.obtener()

    if request.method == "POST":

        try:

            config.umbral_humedad_suelo = int(
                request.POST.get("umbral_humedad_suelo")
            )

            config.umbral_nivel_agua = int(
                request.POST.get("umbral_nivel_agua")
            )

            config.intervalo_actualizacion = int(
                request.POST.get("intervalo_actualizacion")
            )

            config.modo_manual = (
                request.POST.get("modo_manual") == "on"
            )

            config.save()

            messages.success(
                request,
                "Configuración guardada correctamente."
            )

        except Exception:

            messages.error(
                request,
                "Valores inválidos."
            )

        return redirect("configuracion")

    return render(
        request,
        "monitoreo/configuracion.html",
        {
            "config": config
        }
    )