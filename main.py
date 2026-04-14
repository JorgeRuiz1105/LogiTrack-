from validators.validator import validar_archivo
from db_managers.cassandra_manager import CassandraManager
from db_managers.mongo_manager import MongoManager
import uuid
from datetime import datetime

print("=" * 50)
print("FASE 1 - Validando comando.cql")
print("=" * 50)

errores = validar_archivo()

if errores:
    print("El archivo CQL tiene errores, no se puede continuar")
    exit()

print("=" * 50)
print("FASE 2 - Cassandra")
print("=" * 50)

db = CassandraManager()
db.crear_tablas()  # Lee el comando.cql y ejecuta los CREATE TABLE

envio_1 = uuid.UUID('550e8400-e29b-41d4-a716-446655440000')

# Insertar envios
print("Insertando en envios_por_id...")
envios = [
    {"envio_id": envio_1,      "cliente": "TechCorp",    "fecha": "2024-04-05"},
    {"envio_id": uuid.uuid4(), "cliente": "LogiCorp",    "fecha": "2024-04-06"},
    {"envio_id": uuid.uuid4(), "cliente": "FastShip",    "fecha": "2024-04-06"},
    {"envio_id": uuid.uuid4(), "cliente": "MegaStore",   "fecha": "2024-04-07"},
    {"envio_id": uuid.uuid4(), "cliente": "QuickDeliv",  "fecha": "2024-04-07"},
    {"envio_id": uuid.uuid4(), "cliente": "GlobalTrade", "fecha": "2024-04-08"},
    {"envio_id": uuid.uuid4(), "cliente": "NovaCargo",   "fecha": "2024-04-08"},
]
for envio in envios:
    db.insertar_datos("envios_por_id", envio)

# Insertar rutas
print("\nInsertando en seguimiento_ruta...")
rutas = [
    {"envio_id": envios[0]["envio_id"], "timestamp": datetime(2024,4,5,10,0),  "ubicacion": "Bodega Central",   "estado": "Despachado"},
    {"envio_id": envios[1]["envio_id"], "timestamp": datetime(2024,4,6,8,0),   "ubicacion": "Ruta Norte",       "estado": "En tránsito"},
    {"envio_id": envios[2]["envio_id"], "timestamp": datetime(2024,4,6,9,30),  "ubicacion": "Bodega Sur",       "estado": "Despachado"},
    {"envio_id": envios[3]["envio_id"], "timestamp": datetime(2024,4,7,11,0),  "ubicacion": "Ruta Este",        "estado": "En tránsito"},
    {"envio_id": envios[4]["envio_id"], "timestamp": datetime(2024,4,7,14,0),  "ubicacion": "Centro Logístico", "estado": "Despachado"},
    {"envio_id": envios[5]["envio_id"], "timestamp": datetime(2024,4,8,7,0),   "ubicacion": "Ruta Sur",         "estado": "En tránsito"},
    {"envio_id": envios[6]["envio_id"], "timestamp": datetime(2024,4,8,9,0),   "ubicacion": "Bodega Norte",     "estado": "Despachado"},
]
for ruta in rutas:
    db.insertar_datos("seguimiento_ruta", ruta)

# Insertar operadores
print("\nInsertando en operadores_asignados...")
operadores = [
    {"envio_id": envios[0]["envio_id"], "nombre_operador": "Juan Pérez",    "vehiculo": "Camión A-12"},
    {"envio_id": envios[1]["envio_id"], "nombre_operador": "María López",   "vehiculo": "Camión B-05"},
    {"envio_id": envios[2]["envio_id"], "nombre_operador": "Carlos Ruiz",   "vehiculo": "Furgón C-08"},
    {"envio_id": envios[3]["envio_id"], "nombre_operador": "Ana Gómez",     "vehiculo": "Camión D-03"},
    {"envio_id": envios[4]["envio_id"], "nombre_operador": "Pedro Sánchez", "vehiculo": "Furgón E-11"},
    {"envio_id": envios[5]["envio_id"], "nombre_operador": "Laura Torres",  "vehiculo": "Camión F-07"},
    {"envio_id": envios[6]["envio_id"], "nombre_operador": "Diego Mora",    "vehiculo": "Furgón G-02"},
]
for operador in operadores:
    db.insertar_datos("operadores_asignados", operador)

print("=" * 50)
print("FASE 3 - Migración a MongoDB")
print("=" * 50)

# Obtenemos los datos de Cassandra
datos = db.obtener_todo()

# Creamos el migrador pasándole los datos
mongo = MongoManager(datos)

# Transformamos y cargamos en MongoDB
mongo.cargar_en_mongo()

print("\n--- Exportando resultado.json ---")
mongo.exportar_resultado()

# **************CONSULTAS DE PRUEBA******************
print("\nProbando actualización de estado...")
db.actualizar_estado(envio_1, "Entregado")

print("\nObteniendo todos los datos...")
datos = db.obtener_todo()
print(f"  Envíos     : {len(datos['envios'])} registros")
print(f"  Rutas      : {len(datos['rutas'])} registros")
print(f"  Operadores : {len(datos['operadores'])} registros")

print("\n--- Consulta 2: Historial de un envío (primera vez) ---")
mongo.historial_envio("550e8400-e29b-41d4-a716-446655440000")

print("\n--- Misma consulta (debe salir desde cache) ---")
mongo.historial_envio("550e8400-e29b-41d4-a716-446655440000")

db.cerrar()