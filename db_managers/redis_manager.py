import redis
import json

class RedisManager:

    def __init__(self):
        self.cliente = redis.Redis(
            host="localhost",
            port=6379,
            db=0,
            decode_responses=True  # para que retrne strings, no bytes
        )
        print("Conexión exitosa a Redis")

    def obtener(self, envio_id):
        # Buscamos en cache con el id del envío como clave
        cache_key = f"envio:{envio_id}"
        data = self.cliente.get(cache_key)

        if data:
            print("Consulta desde Cache (Redis)")
            return json.loads(data)  # convertimos el string de vuelta a dict

        return None  # no está en cache

    def guardar(self, envio_id, historial):
        # Guardamos el historial en Redis por 60 segundos
        cache_key = f"envio:{envio_id}"
        self.cliente.setex(cache_key, 60, json.dumps(historial))
        print("Historial guardado en Redis por 60 segundos")

    def cerrar(self):
        self.cliente.close()
        print("🔌 Conexión Redis cerrada")