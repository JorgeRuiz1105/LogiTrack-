from cassandra.cluster import Cluster
import uuid
from datetime import datetime
import os

class CassandraManager:

    def __init__(self):
        # Conectamos al cluster de Cassandra (corre en Docker)
        self.cluster = Cluster(['127.0.0.1'])
        self.session = self.cluster.connect()

        # Seleccionamos el keyspace que ya creamos
        self.session.set_keyspace('logitrack')
        print("Conexión exitosa a Cassandra - keyspace: logitrack")

    def crear_tablas(self):
        # Leemos el comando.cql y ejecutamos cada CREATE TABLE
        base = os.path.dirname(os.path.abspath(__file__))
        ruta_cql = os.path.join(base, "..", "cql", "comando.cql")

        with open(ruta_cql, "r", encoding="utf-8") as f:
            cql = f.read()

        # Separamos por ";" y ejecutamos cada comando
        comandos = [c.strip() for c in cql.split(";") if c.strip()]

        for comando in comandos:
            # Agregamos IF NOT EXISTS para no fallar si ya existe
            comando_seguro = comando.replace(
                "CREATE TABLE",
                "CREATE TABLE IF NOT EXISTS",
                1
            )
            self.session.execute(comando_seguro)
            print(f"Tabla creada/verificada")

        print("Todas las tablas listas\n")

    def insertar_datos(self, tabla, datos):
        # Armamos el INSERT dinámicamente según el diccionario que recibamos
        columnas = ", ".join(datos.keys())
        valores  = ", ".join(["%s"] * len(datos))

        query = f"INSERT INTO {tabla} ({columnas}) VALUES ({valores})"

        self.session.execute(query, list(datos.values()))
        print(f"Registro insertado en '{tabla}'")

    def actualizar_estado(self, envio_id, nuevo_estado):
        # Primero verificamos si el registro existe en seguimiento_ruta
        query_check = "SELECT envio_id FROM seguimiento_ruta WHERE envio_id = %s LIMIT 1"
        resultado = self.session.execute(query_check, [envio_id])

        if resultado.one() is None:
            print(f"El envío {envio_id} no existe, no se puede actualizar")
            return

        # Obtenemos todos los timestamps de ese envio para actualizar cada fila
        filas = self.session.execute(
            "SELECT envio_id, timestamp FROM seguimiento_ruta WHERE envio_id = %s",
            [envio_id]
        )

        # En Cassandra un UPDATE funciona como un INSERT — sobreescribe el campo
        query_update = "UPDATE seguimiento_ruta SET estado = %s WHERE envio_id = %s AND timestamp = %s"
        for fila in filas:
            self.session.execute(query_update, [nuevo_estado, fila.envio_id, fila.timestamp])

        print(f"Estado actualizado a '{nuevo_estado}' para envío {envio_id}")

    def obtener_todo(self):
        # Traemos todos los datos de las 3 tablas para usarlos en la Fase 3
        envios     = list(self.session.execute("SELECT * FROM envios_por_id"))
        rutas      = list(self.session.execute("SELECT * FROM seguimiento_ruta"))
        operadores = list(self.session.execute("SELECT * FROM operadores_asignados"))

        return {
            "envios": envios,
            "rutas": rutas,
            "operadores": operadores
        }

    def cerrar(self):
        self.cluster.shutdown()
        print("Conexión cerrada")