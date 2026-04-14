import json

from pymongo import MongoClient
from db_managers.redis_manager import RedisManager
import os

class MongoManager:

    def __init__(self, datos_cassandra):
        self.datos = datos_cassandra

        self.cliente = MongoClient("mongodb://localhost:27017/")
        self.db = self.cliente["logitrack"]
        self.coleccion = self.db["ReporteConsolidado"]

        # Instanciamos el redis manager aquí
        self.redis = RedisManager()

        print("Conexión exitosa a MongoDB - db: logitrack")

    def transformar(self):
        envios     = self.datos["envios"]
        rutas      = self.datos["rutas"]
        operadores = self.datos["operadores"]

        operadores_dict = {}
        for op in operadores:
            operadores_dict[str(op.envio_id)] = {
                "nombre_operador": op.nombre_operador,
                "vehiculo": op.vehiculo
            }

        rutas_dict = {}
        for ruta in rutas:
            envio_id = str(ruta.envio_id)

            if envio_id not in rutas_dict:
                rutas_dict[envio_id] = []

            rutas_dict[envio_id].append({
                "timestamp": ruta.timestamp.isoformat(sep=" "),
                "ubicacion": ruta.ubicacion,
                "estado":    ruta.estado
            })

        for envio_id in rutas_dict:
            rutas_dict[envio_id].sort(key=lambda x: x["timestamp"])

        documentos = []
        for envio in envios:
            envio_id = str(envio.envio_id)

            documento = {
                "_id":      envio_id,
                "cliente":  envio.cliente,
                "fecha":    str(envio.fecha),
                "operador": operadores_dict.get(envio_id, {}),
                "ruta":     rutas_dict.get(envio_id, [])
            }

            documentos.append(documento)

        return documentos

    def cargar_en_mongo(self):
        documentos = self.transformar()

        self.coleccion.delete_many({})

        if documentos:
            self.coleccion.insert_many(documentos)

        print(f"{len(documentos)} documentos insertados en ReporteConsolidado\n")

    def envios_por_operador(self, nombre_operador):
        cantidad = self.coleccion.count_documents({
            "operador.nombre_operador": nombre_operador
        })

        print(f"El operador '{nombre_operador}' tiene {cantidad} envío(s)")
        return cantidad

    def historial_envio(self, envio_id):
        # 1. Revisar primero en Redis
        historial = self.redis.obtener(envio_id)

        if historial:
            # Si está en cache, lo usamos directamente
            print(f"Historial del envío {envio_id}:")
            for evento in historial:
                print(f"  {evento['timestamp']} | {evento['ubicacion']} | {evento['estado']}")
            return historial

        # 2. Si no está en cache, buscar en MongoDB
        print("No está en cache, consultando MongoDB...")
        documento = self.coleccion.find_one({"_id": envio_id})

        if not documento:
            print(f"No se encontró el envío {envio_id}")
            return None

        historial = documento.get("ruta", [])

        # 3. Guardar en Redis para la próxima consulta
        self.redis.guardar(envio_id, historial)

        print(f"Historial del envío {envio_id}:")
        for evento in historial:
            print(f"  {evento['timestamp']} | {evento['ubicacion']} | {evento['estado']}")

        return historial

    def exportar_resultado(self):
        # Traemos todos los documentos de la colección
        documentos = list(self.coleccion.find())

        # Guardamos en resultado.json en la carpeta outputs/
        base = os.path.dirname(os.path.abspath(__file__))
        ruta_output = os.path.join(base, "..", "outputs", "resultado.json")

        with open(ruta_output, "w", encoding="utf-8") as f:
            json.dump(documentos, f, indent=4, ensure_ascii=False)

        print(f"resultado.json exportado con {len(documentos)} documentos")

    def cerrar(self):
        self.redis.cerrar()
        self.cliente.close()
        print("🔌 Conexión MongoDB cerrada")