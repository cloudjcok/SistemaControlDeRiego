from django.contrib import admin
from .models import Lectura, Configuracion, EstadoSistema


@admin.register(Lectura)
class LecturaAdmin(admin.ModelAdmin):
    list_display = ('fecha_hora', 'humedad_suelo', 'nivel_agua', 'temperatura',
                     'humedad_ambiente', 'bomba_encendida')
    list_filter = ('bomba_encendida', 'fecha_hora')


@admin.register(Configuracion)
class ConfiguracionAdmin(admin.ModelAdmin):
    list_display = ('umbral_humedad_suelo', 'umbral_nivel_agua',
                     'intervalo_actualizacion', 'modo_manual')


@admin.register(EstadoSistema)
class EstadoSistemaAdmin(admin.ModelAdmin):
    list_display = ('arduino_conectado', 'sensor_dht_error',
                     'sensor_nivel_error', 'ultima_actualizacion')
