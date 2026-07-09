"""
Comando: python manage.py leer_arduino

Puente entre el Arduino y Django.

Lee cada linea enviada por el Arduino.

Espera formato CSV:
  humedad_suelo,nivel_agua,temperatura,humedad_ambiente,bomba(0/1)

Guarda cada lectura en el modelo Lectura.
"""

import time
import serial

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from monitoreo.models import Lectura, Configuracion, EstadoSistema


class Command(BaseCommand):
    help = "Lee datos del Arduino por puerto serial y los guarda en la base de datos"

    def handle(self, *args, **options):
        puerto = settings.ARDUINO_PUERTO
        baudrate = settings.ARDUINO_BAUDRATE

        self.stdout.write(self.style.WARNING(f"Conectando a {puerto} @ {baudrate} baudios..."))

        estado = EstadoSistema.obtener()
        ultima_config_enviada = None

        while True:
            try:
                with serial.Serial(puerto, baudrate, timeout=2) as arduino:
                    time.sleep(2)  # esperar estabilidad (Arduino puede reiniciarse al abrir serial)

                    estado.arduino_conectado = True
                    estado.sensor_dht_error = False
                    estado.sensor_nivel_error = False
                    estado.save()
                    self.stdout.write(self.style.SUCCESS(f"Conectado a {puerto}"))

                    while True:
                        # Enviar configuracion si cambió
                        config = Configuracion.obtener()
                        if config.actualizado != ultima_config_enviada:
                            self._enviar_configuracion(arduino, config)
                            ultima_config_enviada = config.actualizado

                        linea = arduino.readline().decode('utf-8', errors='ignore').strip()
                        print(f"Llegó del Arduino: '{linea}'")
                        if not linea:
                            continue

                        # Algunos Arduinos envían líneas extra; intentamos parsear CSV y si no, ignoramos.
                        datos = self._parse_csv_line(linea)
                        if not datos:
                            continue

                        self._procesar_linea(datos, estado)

            except serial.SerialException as e:
                estado.arduino_conectado = False
                estado.save()
                self.stdout.write(self.style.ERROR(
                    f"No se pudo conectar a {puerto}: {e}. Reintentando en 5s..."
                ))
                time.sleep(5)
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("Detenido manualmente."))
                break

    def _enviar_configuracion(self, arduino, config):
        comandos = [
            f"SET_UMBRAL_SUELO:{config.umbral_humedad_suelo}",
            f"SET_UMBRAL_AGUA:{config.umbral_nivel_agua}",
            f"SET_INTERVALO:{config.intervalo_actualizacion}",
            "MODO_MANUAL_ON" if config.modo_manual else "MODO_MANUAL_OFF",
        ]
        for c in comandos:
            arduino.write((c + "\n").encode('utf-8'))
            time.sleep(0.1)
        self.stdout.write(self.style.SUCCESS("Configuracion enviada al Arduino"))

    def _parse_csv_line(self, linea: str):
        # 1. Ignorar cualquier línea que no empiece con "DATA:"
        if not linea.startswith("DATA:"):
            return None

        # 2. Limpiar el prefijo "DATA:" para quedarnos solo con los números
        linea_limpia = linea.replace("DATA:", "")

        # 3. Separar por comas
        partes = linea_limpia.split(',')
        if len(partes) != 5:
            return None

        partes = [p.strip() for p in partes]

        try:
            humedad_suelo = int(partes[0])
            nivel_agua = int(partes[1])
            temperatura = float(partes[2])
            humedad_ambiente = float(partes[3])
            bomba_encendida = partes[4] == '1'
        except ValueError:
            return None

        return humedad_suelo, nivel_agua, temperatura, humedad_ambiente, bomba_encendida

    def _procesar_linea(self, datos, estado: EstadoSistema):
        humedad_suelo, nivel_agua, temperatura, humedad_ambiente, bomba_encendida = datos

        # Arduino puede enviar -1 cuando falla DHT11
        estado.sensor_dht_error = (temperatura == -1 or humedad_ambiente == -1)
        estado.sensor_nivel_error = (nivel_agua == -1)
        estado.arduino_conectado = True
        estado.save()

        Lectura.objects.create(
            humedad_suelo=humedad_suelo,
            nivel_agua=nivel_agua,
            temperatura=temperatura,
            humedad_ambiente=humedad_ambiente,
            bomba_encendida=bomba_encendida,
        )

        self.stdout.write(
            f"[{timezone.localtime(timezone.now()):%H:%M:%S}] suelo={humedad_suelo} agua={nivel_agua} "
            f"temp={temperatura} hum={humedad_ambiente} bomba={bomba_encendida}"
        )

