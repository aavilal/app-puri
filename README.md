# Ingresos por venta de garrafones — App en Streamlit

App para registrar cada día los ingresos por venta de garrafones.
Un registro por día: si ya existe uno para esa fecha, al guardar se actualiza.
La fecha y el mes usan la hora de America/Mexico_City, y el mes se muestra en español.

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
- `requirements.txt` — dependencias (`streamlit`, `pandas`, `supabase`)
- `supabase.sql` — SQL para crear la tabla en Supabase
- Sin Supabase, la app usa un archivo local `ingresos.db` (SQLite).
  Ese archivo se crea solo y se puede perder al reiniciar Streamlit Cloud.

## Base de datos con Supabase (recomendado)

### 1. Crear el proyecto en Supabase
1. Entra a https://supabase.com/dashboard con tu cuenta.
2. Pulsa **New project**.
3. Nombre: `app-puri`, ponle una contraseña a la base y elige una región cercana, por ejemplo `US East (N. Virginia)`.
4. Espera a que el proyecto se cree.

### 2. Crear la tabla
1. En el proyecto, ve a **SQL Editor** -> **New query**.
2. Pega el contenido de `supabase.sql` y pulsa **Run**.

### 3. Copiar la URL y la clave anon
1. Ve a **Project Settings** -> **API**.
2. Copia **Project URL** y la clave **anon public**.
3. No uses la clave `service_role` en la app.

### 4. Ponerlas en Streamlit Cloud (Secrets, no en GitHub)
1. En Streamlit Cloud, abre tu app -> **Settings** -> **Secrets**.
2. Pega esto, con tus valores:
```
SUPABASE_URL = "https://TU-PROYECTO.supabase.co"
SUPABASE_KEY = "TU-CLAVE-ANON"
```
3. Guarda y reinicia la app. Arriba debe decir
   "Base de datos: Supabase (permanente y compartida)".
4. Sin esos Secrets, la app sigue funcionando con la base local.

## Cómo publicarla para compartirla

La app ya está en GitHub en `aavilal/app-puri` y desplegada en Streamlit Cloud.
Cada vez que se sube un cambio a GitHub, Streamlit Cloud lo toma solo.

Para probar en tu computadora:
```bash
pip install -r requirements.txt
streamlit run app.py
```
Se abre en http://localhost:8501

## Privacidad

La app no tiene contraseña por sí misma. Si quieres que solo tu
equipo la vea, en Streamlit Cloud puedes ponerle contraseña en
**Settings → App password**, o compartir el enlace solo con ellos.
La clave anon de Supabase permite leer y escribir en esa tabla,
así que no la compartas fuera de los Secrets de Streamlit.
