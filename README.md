# Ingresos por venta de garrafones — App en Streamlit

App para registrar cada día los ingresos por venta de garrafones.
Un registro por día: si ya existe uno para esa fecha, al guardar se actualiza.

## Qué guarda cada registro

- Fecha
- Cantidad de garrafones rellenados
- Ingreso por garrafones rellenados ($)
- Cantidad de garrafones nuevos vendidos
- Ingreso por garrafones nuevos ($)
- Notas (opcional)

La app calcula el total del día, muestra el resumen del mes
(ingreso total, rellenados, nuevos y días registrados), una gráfica
de los últimos 14 días y el historial con opción de eliminar.
También permite descargar el historial en CSV.

## Archivos

- `app.py` — la app completa
- `requirements.txt` — dependencias (`streamlit`, `pandas`)
- La base de datos es `ingresos.db` (SQLite). Se crea sola al
  guardar el primer registro, en la misma carpeta que `app.py`.

## Cómo publicarla para compartirla

### 1. Subir el código a GitHub
1. Crea una cuenta gratis en https://github.com si no tienes.
2. Crea un repositorio nuevo, por ejemplo `ingresos-garrafones`.
3. Sube `app.py` y `requirements.txt` a ese repositorio.

### 2. Publicarla en Streamlit Cloud (gratis)
1. Entra a https://share.streamlit.io con tu cuenta de GitHub.
2. Pulsa **Create app** / **New app**.
3. Elige tu repositorio, la rama `main` y como archivo principal `app.py`.
4. Pulsa **Deploy** y espera a que termine.
5. Copia el enlace que te da Streamlit y compártelo con quien
   quieras. Todas las personas con el enlace ven y guardan en la
   misma base de datos del servidor.

### 3. Probarla en tu computadora (opcional)
```bash
pip install -r requirements.txt
streamlit run app.py
```
Se abre en http://localhost:8501

## Importante sobre los datos compartidos

En Streamlit Cloud los datos viven en el archivo `ingresos.db`
del servidor donde corre la app, y todas las personas con el enlace
comparten esa misma base. Es práctico para un equipo pequeño.

Ese archivo puede perderse si la app se reinicia o se vuelve a
desplegar desde cero. Para que los datos sean permanentes, el paso
siguiente es conectarla a una base externa gratuita como Supabase
o a Google Sheets, en lugar de SQLite. Si quieres, pídeme ese cambio
y te dejo la versión con Supabase.

## Privacidad

La app no tiene contraseña por sí misma. Si quieres que solo tu
equipo la vea, en Streamlit Cloud puedes ponerle contraseña en
**Settings → App password**, o compartir el enlace solo con ellos.
