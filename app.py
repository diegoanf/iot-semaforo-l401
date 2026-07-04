from flask import Flask, render_template, redirect, url_for
import paho.mqtt.client as mqtt
import requests
import json
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_TOPIC_CMD = os.getenv("MQTT_TOPIC_CMD", "semaforo/comando")
MQTT_TOPIC_STATE = os.getenv("MQTT_TOPIC_STATE", "semaforo/estado")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_TABLE = os.getenv("SUPABASE_TABLE", "eventos_semaforo")

estado_actual = "SIN DATOS"
monitor = []


def agregar_monitor(texto):
    hora = datetime.now().strftime("%H:%M:%S")
    linea = f"[{hora}] {texto}"
    print(linea)

    monitor.insert(0, linea)

    if len(monitor) > 30:
        monitor.pop()


def registrar_supabase(origen, estado, detalle, verde=False, amarillo=False, rojo=False):
    if not SUPABASE_URL or not SUPABASE_KEY:
        agregar_monitor("ERROR: Supabase no está configurado en .env")
        return

    url = f"{SUPABASE_URL}/rest/v1/{SUPABASE_TABLE}"

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal"
    }

    datos = {
        "origen": origen,
        "estado": estado,
        "detalle": detalle,
        "led_verde": verde,
        "led_amarillo": amarillo,
        "led_rojo": rojo
    }

    try:
        respuesta = requests.post(url, headers=headers, json=datos, timeout=8)

        if respuesta.status_code in [200, 201, 204]:
            agregar_monitor(f"Registro guardado en Supabase: {origen} | {estado}")
        else:
            agregar_monitor(f"ERROR Supabase {respuesta.status_code}: {respuesta.text}")

    except Exception as error:
        agregar_monitor(f"ERROR al conectar con Supabase: {error}")


def obtener_eventos_supabase():
    if not SUPABASE_URL or not SUPABASE_KEY:
        return "Supabase no configurado."

    url = f"{SUPABASE_URL}/rest/v1/{SUPABASE_TABLE}?select=*&order=created_at.desc&limit=10"

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}"
    }

    try:
        respuesta = requests.get(url, headers=headers, timeout=8)

        if respuesta.status_code != 200:
            return f"Error Supabase {respuesta.status_code}: {respuesta.text}"

        eventos = respuesta.json()

        if not eventos:
            return "No existen registros todavía."

        lineas = []

        for evento in eventos:
            fecha = evento.get("created_at", "")
            origen = evento.get("origen", "")
            estado = evento.get("estado", "")
            detalle = evento.get("detalle", "")
            verde = evento.get("led_verde", False)
            amarillo = evento.get("led_amarillo", False)
            rojo = evento.get("led_rojo", False)

            linea = f"{fecha} | {origen} | {estado} | V:{verde} A:{amarillo} R:{rojo} | {detalle}"
            lineas.append(linea)

        return "\n".join(lineas)

    except Exception as error:
        return f"Error consultando Supabase: {error}"


def on_connect(client, userdata, flags, rc):
    agregar_monitor(f"Conectado a MQTT con código {rc}")
    client.subscribe(MQTT_TOPIC_STATE)
    agregar_monitor(f"Suscrito al topic: {MQTT_TOPIC_STATE}")


def on_message(client, userdata, msg):
    global estado_actual

    texto = msg.payload.decode("utf-8", errors="replace")
    agregar_monitor(f"Mensaje recibido desde ESP32: {texto}")

    try:
        datos = json.loads(texto)

        estado_actual = datos.get("estado", "DESCONOCIDO")
        verde = bool(datos.get("verde", False))
        amarillo = bool(datos.get("amarillo", False))
        rojo = bool(datos.get("rojo", False))

        registrar_supabase(
            origen="ESP32",
            estado=estado_actual,
            detalle="Confirmación física recibida desde ESP32",
            verde=verde,
            amarillo=amarillo,
            rojo=rojo
        )

    except Exception:
        estado_actual = texto

        registrar_supabase(
            origen="ESP32",
            estado=texto,
            detalle="Mensaje MQTT recibido sin formato JSON"
        )


mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message


try:
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
    mqtt_client.loop_start()
except Exception as error:
    agregar_monitor(f"ERROR conectando a MQTT: {error}")


@app.route("/")
def index():
    texto_monitor = "\n".join(monitor)
    texto_supabase = obtener_eventos_supabase()

    return render_template(
        "index.html",
        estado=estado_actual,
        monitor=texto_monitor,
        supabase=texto_supabase
    )


@app.route("/control/<estado>")
def control(estado):
    estado = estado.upper()

    estados_validos = ["NORMAL", "ADVERTENCIA", "ALERTA", "APAGADO"]

    if estado not in estados_validos:
        agregar_monitor(f"Estado inválido solicitado: {estado}")
        return redirect(url_for("index"))

    mqtt_client.publish(MQTT_TOPIC_CMD, estado)

    agregar_monitor(f"Orden enviada desde Flask hacia ESP32: {estado}")

    registrar_supabase(
        origen="FLASK",
        estado=estado,
        detalle="Orden enviada desde interfaz Flask"
    )

    return redirect(url_for("index"))


if __name__ == "__main__":
    agregar_monitor("Iniciando sistema IoT Semáforo")
    app.run(host="0.0.0.0", port=5000, debug=False)
