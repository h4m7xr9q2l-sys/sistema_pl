# Sistema de planificación óptima de la producción

Aplicación web en Python (Streamlit) con base de datos PostgreSQL que resuelve problemas de programación lineal de asignación de recursos: mezcla de producción, dieta, planificación agrícola y otros con la misma estructura. El usuario registra productos, recursos y consumos; el sistema construye el modelo, lo resuelve con el solver HiGHS, presenta el análisis de sensibilidad y guarda escenarios para compararlos.

## Requisitos

| Programa | Versión | Notas para Windows |
|---|---|---|
| Python | 3.11 o superior | Descargar de python.org. En el instalador, marcar **Add python.exe to PATH**. |
| PostgreSQL | 15 o superior | Descargar el instalador de postgresql.org (incluye pgAdmin). Anotar la contraseña del usuario `postgres` que se define durante la instalación. |

## 1. Obtener el proyecto

Descomprimir el archivo `.zip` del proyecto. La carpeta `venv` **no** se comparte: cada integrante crea la suya en el paso 3.

## 2. Crear la base de datos

Los scripts de la carpeta `sql/` se ejecutan en este orden:

| Script | Contenido |
|---|---|
| `01_crear_tablas.sql` | Crea las siete tablas. **Borra las tablas y sus datos si ya existen.** |
| `02_datos_ejemplo.sql` | Caso de prueba: taller textil. Debe ejecutarse justo después del 01. |
| `03_casos_validacion.sql` | Casos de validación: desayuno escolar, ensambladora de computadoras y planificación agrícola. |

### En Windows (con pgAdmin)

1. Abrir pgAdmin y conectarse al servidor con la contraseña de `postgres`.
2. Clic derecho en **Databases** > **Create** > **Database**. Nombre: `sistema_pl`. Guardar.
3. Clic derecho en `sistema_pl` > **Query Tool**.
4. Con el ícono de carpeta (**Open File**), abrir `sql/01_crear_tablas.sql` y ejecutarlo con **F5**.
5. Repetir el paso 4 con `02_datos_ejemplo.sql` y después con `03_casos_validacion.sql`.

### En Linux (desde la terminal, en la carpeta del proyecto)

```bash
createdb sistema_pl
psql -d sistema_pl -f sql/01_crear_tablas.sql
psql -d sistema_pl -f sql/02_datos_ejemplo.sql
psql -d sistema_pl -f sql/03_casos_validacion.sql
```

## 3. Crear el entorno virtual e instalar las librerías

### En Windows (terminal abierta en la carpeta del proyecto)

```
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Si PowerShell muestra un error de permisos al activar el entorno, ejecutar una sola vez el siguiente comando y volver a activar:

```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### En Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Con el entorno activado, la terminal muestra `(venv)` al inicio de la línea.

## 4. Configurar la conexión a la base de datos

### En Windows

1. Copiar el archivo `.env.example` y nombrar la copia `.env` (en la misma carpeta).
2. Abrir `.env` con el Bloc de notas y reemplazar `su_contrasena` por la contraseña del usuario `postgres`.

El archivo `.env` contiene una contraseña: no debe compartirse ni subirse a ningún repositorio.

### En Linux

No se necesita `.env` si el usuario de Linux tiene acceso a PostgreSQL sin contraseña (por ejemplo, si `psql -l` funciona en la terminal). En otro caso, seguir los mismos pasos que en Windows.

## 5. Ejecutar la aplicación

Con el entorno activado y desde la carpeta del proyecto:

```
streamlit run app.py
```

La aplicación se abre en el navegador en `http://localhost:8501`. Si la página queda en blanco, probar con `http://127.0.0.1:8501`. Para detenerla, presionar **Ctrl + C** en la terminal.

## Estructura del proyecto

```
sistema_pl/
    app.py              interfaz web (Streamlit)
    requirements.txt    librerías necesarias
    .env.example        plantilla de configuración de la conexión
    sql/                scripts de creación de tablas y de casos
    src/
        conexion.py     conexión a PostgreSQL
        datos.py        lectura y registro de casos, productos, recursos y consumos
        modelo.py       construcción y resolución del modelo (PuLP y HiGHS)
        sensibilidad.py holguras, precios sombra y costos reducidos
        escenarios.py   guardado y comparación de escenarios
        reportes.py     reportes en texto para la terminal
```

## Problemas frecuentes

| Mensaje o síntoma | Solución |
|---|---|
| `password authentication failed` | La contraseña del archivo `.env` no es correcta. |
| `role "..." does not exist` | Falta el archivo `.env`, o `DB_USER` no es `postgres`. |
| `database "sistema_pl" does not exist` | Falta crear la base de datos (paso 2). |
| `ModuleNotFoundError` | El entorno virtual no está activado, o falta `pip install -r requirements.txt`. |
| `No module named 'src'` | La terminal no está en la carpeta principal del proyecto. |
| Tildes que se ven como símbolos extraños | Volver a ejecutar los scripts SQL desde pgAdmin. |

## Integrantes

- Ajata Calleconde Walter
- (completar)