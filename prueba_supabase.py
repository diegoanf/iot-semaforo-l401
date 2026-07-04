import requests

SUPABASE_URL = "https://zeghsddoxdktlynlxnmc.supabase.co"
SUPABASE_KEY = "sb_publishable_L8ZHV8FDoa3HYg_EO4rfIg_rnFWd4Dm"
SUPABASE_TABLE = "eventos_semaforo"

url = f"{SUPABASE_URL}/rest/v1/{SUPABASE_TABLE}"

headers = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

datos = {
    "origen": "PRUEBA",
    "estado": "NORMAL",
    "detalle": "Prueba inicial desde Python",
    "led_verde": True,
    "led_amarillo": False,
    "led_rojo": False
}

print("Probando conexión con Supabase...")
print("URL usada:")
print(url)
print()

respuesta = requests.post(url, headers=headers, json=datos, timeout=10)

print("Código de respuesta:")
print(respuesta.status_code)
print()

print("Respuesta de Supabase:")
print(respuesta.text)
