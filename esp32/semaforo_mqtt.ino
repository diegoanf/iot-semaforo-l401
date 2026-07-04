#include <WiFi.h>
#include <PubSubClient.h>

const char* ssid = "iPhone de Diego";
const char* password = "123456789";

const char* mqtt_server = "172.20.10.2";
const int mqtt_port = 1883;

const char* topic_comando = "semaforo/comando";
const char* topic_estado = "semaforo/estado";

const int ledVerde = 25;
const int ledAmarillo = 26;
const int ledRojo = 27;

String estadoActual = "APAGADO";

WiFiClient espClient;
PubSubClient client(espClient);

unsigned long ultimoReporte = 0;

void apagarLeds() {
  digitalWrite(ledVerde, LOW);
  digitalWrite(ledAmarillo, LOW);
  digitalWrite(ledRojo, LOW);
}

void aplicarEstado(String estado) {
  apagarLeds();

  if (estado == "NORMAL") {
    digitalWrite(ledVerde, HIGH);
  }

  if (estado == "ADVERTENCIA") {
    digitalWrite(ledAmarillo, HIGH);
  }

  if (estado == "ALERTA") {
    digitalWrite(ledRojo, HIGH);
  }

  if (estado == "APAGADO") {
    apagarLeds();
  }

  estadoActual = estado;
}

void publicarEstado(String detalle) {
  int verde = digitalRead(ledVerde);
  int amarillo = digitalRead(ledAmarillo);
  int rojo = digitalRead(ledRojo);

  String mensaje = "{";
  mensaje += "\"estado\":\"" + estadoActual + "\",";
  mensaje += "\"verde\":" + String(verde) + ",";
  mensaje += "\"amarillo\":" + String(amarillo) + ",";
  mensaje += "\"rojo\":" + String(rojo) + ",";
  mensaje += "\"detalle\":\"" + detalle + "\"";
  mensaje += "}";

  client.publish(topic_estado, mensaje.c_str());

  Serial.print("Estado publicado: ");
  Serial.println(mensaje);
}

void callback(char* topic, byte* payload, unsigned int length) {
  String comando = "";

  for (unsigned int i = 0; i < length; i++) {
    comando += (char)payload[i];
  }

  comando.trim();
  comando.toUpperCase();

  Serial.print("Comando recibido: ");
  Serial.println(comando);

  if (
    comando == "NORMAL" ||
    comando == "ADVERTENCIA" ||
    comando == "ALERTA" ||
    comando == "APAGADO"
  ) {
    aplicarEstado(comando);
    publicarEstado("Comando aplicado en ESP32");
  } else {
    Serial.println("Comando no valido");
  }
}

void conectarWiFi() {
  Serial.println();
  Serial.print("Conectando a WiFi: ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi conectado");
  Serial.print("IP del ESP32: ");
  Serial.println(WiFi.localIP());
}

void reconectarMQTT() {
  while (!client.connected()) {
    Serial.print("Conectando a MQTT... ");

    String clientId = "ESP32-SEMAFORO-";
    clientId += String(random(0xffff), HEX);

    if (client.connect(clientId.c_str())) {
      Serial.println("conectado");

      client.subscribe(topic_comando);

      Serial.print("Suscrito a: ");
      Serial.println(topic_comando);

      publicarEstado("ESP32 conectado al broker MQTT");
    } else {
      Serial.print("fallo, rc=");
      Serial.print(client.state());
      Serial.println(" reintentando en 5 segundos");

      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(ledVerde, OUTPUT);
  pinMode(ledAmarillo, OUTPUT);
  pinMode(ledRojo, OUTPUT);

  aplicarEstado("APAGADO");

  conectarWiFi();

  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) {
    reconectarMQTT();
  }

  client.loop();

  if (millis() - ultimoReporte > 5000) {
    publicarEstado("Reporte periodico del estado fisico");
    ultimoReporte = millis();
  }
}
