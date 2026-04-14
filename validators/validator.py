import json
import re
import os
from jsonschema import validate, ValidationError

def validar_archivo():
    base = os.path.dirname(os.path.abspath(__file__))

    with open(os.path.join(base, "..", "schemas", "schema_validator.json"), "r", encoding="utf-8") as f:
        schema = json.load(f) #Cargamos el schema json

    with open(os.path.join(base, "..", "cql", "comando.cql"), "r", encoding="utf-8") as f:
        cql = f.read() #Cargamos el comando.cql

    comandos = cql.split(";")
    comandos = [c.strip() for c in comandos if c.strip()]
    #Dividimos donde haya un ';' para tener cada comando de creacion de tabla

    print(f"Se encontraron {len(comandos)} comandos en el archivo\n")

    errores_totales = []  # acumulamos errores de todas las tablas

    for i, comando in enumerate(comandos, 1):
        print(f"***Comando {i}***")

        if "CREATE TABLE" not in comando.upper():
            print("No es un CREATE TABLE, se omite\n")
            continue

        match_tabla = re.search(r"CREATE TABLE\s+(\w+)\s*\(", comando, re.IGNORECASE)
        if not match_tabla:
            print("No se pudo leer el nombre de la tabla\n")
            continue

        table_name = match_tabla.group(1).lower()
        print(f"Tabla encontrada: {table_name}")

        inicio = comando.index("(")
        cuerpo = comando[inicio + 1:].strip()
        if cuerpo.endswith(")"):
            cuerpo = cuerpo[:-1]

        # Extrawr PRIMARY KEY antes del split para que la coma dentro no interfiera
        primary_key = None
        match_pk = re.search(r"PRIMARY KEY\s*\(([^)]+)\)", cuerpo, re.IGNORECASE)
        if match_pk:
            campos_pk = [c.strip().lower() for c in match_pk.group(1).split(",")]
            primary_key = campos_pk[0] if len(campos_pk) == 1 else campos_pk
            # Eliminar la línea de PK del cuerpo para que no interfiera con las columnas
            cuerpo = re.sub(r",?\s*PRIMARY KEY\s*\([^)]+\)", "", cuerpo, flags=re.IGNORECASE)

        # Ahora sí hacer el split para las columnas
        lineas = [linea.strip() for linea in cuerpo.split(",")]

        columns = {}
        for linea in lineas:
            linea = linea.strip()
            partes = linea.split()
            if len(partes) >= 2:
                nombre_col = partes[0].lower()
                tipo_col   = partes[1].lower()
                columns[nombre_col] = tipo_col

        print(f"Columnas: {columns}")
        print(f"Primary key: {primary_key}")

        tabla_parseada = {
            "table_name": table_name,
            "columns": columns,
            "primary_key": primary_key
        }

        try:
            validate(instance=[tabla_parseada], schema=schema)
            print(f"La tabla '{table_name}' es válida\n")
        except ValidationError as e:
            print(f"Error en la tabla '{table_name}': {e.message}\n")
            errores_totales.append({
                "tabla": table_name,
                "error": e.message
            })

    return errores_totales


# Si se ejecuta directamente, corre la validación sola
if __name__ == "__main__":
    errores = validar_archivo()
    if not errores:
        print("Todos los comandos son válidos.")
    else:
        print(f"Se encontraron errores en {len(errores)} tabla(s).")