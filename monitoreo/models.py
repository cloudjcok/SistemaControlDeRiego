from django.db import models


class Lectura(models.Model):
    """Cada fila = una medicion que llega desde el Arduino."""
    fecha_hora = models.DateTimeField(auto_now_add=True)
    humedad_suelo = models.IntegerField(help_text="Valor analogico 0-1023")
    nivel_agua = models.IntegerField(help_text="Valor analogico 0-1023")
    temperatura = models.FloatField()
    humedad_ambiente = models.FloatField()
    bomba_encendida = models.BooleanField(default=False)

    class Meta:
        ordering = ['-fecha_hora']

    def __str__(self):
        return f"{self.fecha_hora:%d/%m/%Y %H:%M:%S} - Suelo:{self.humedad_suelo}"


class Configuracion(models.Model):
    """
    Guarda un solo registro (singleton) con los parametros configurables
    desde la pagina de Configuracion, sin tocar el codigo del Arduino.
    """
    umbral_humedad_suelo = models.IntegerField(default=500)
    umbral_nivel_agua = models.IntegerField(default=300)
    intervalo_actualizacion = models.IntegerField(
        default=2000, help_text="Milisegundos entre lecturas del Arduino"
    )
    modo_manual = models.BooleanField(default=False)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuracion"
        verbose_name_plural = "Configuracion"

    def __str__(self):
        return "Configuracion del sistema"

    @classmethod
    def obtener(cls):
        """Devuelve siempre la misma fila de configuracion (la crea si no existe)."""
        config, _creada = cls.objects.get_or_create(pk=1)
        return config


class EstadoSistema(models.Model):
    """
    Fila unica que indica si el puerto serial esta conectado
    y si hubo errores leyendo sensores (para las Alertas).
    """
    arduino_conectado = models.BooleanField(default=False)
    sensor_dht_error = models.BooleanField(default=False)
    sensor_nivel_error = models.BooleanField(default=False)
    ultima_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Estado del sistema"
        verbose_name_plural = "Estado del sistema"

    @classmethod
    def obtener(cls):
        estado, _creado = cls.objects.get_or_create(pk=1)
        return estado
