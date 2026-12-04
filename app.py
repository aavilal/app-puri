"""Ingresos por venta de garrafones - App en Streamlit con Supabase.

Base de datos:
- Si en Streamlit Cloud configuras los Secrets SUPABASE_URL y
  SUPABASE_KEY, la app guarda en Supabase (Postgres). Esa es la
  base permanente y compartida: todos los que entren con el enlace
  ven y guardan en la misma tabla.
- Si no hay Secrets, usa un archivo local ingresos.db (SQLite)
  como respaldo. En Streamlit Cloud ese archivo se puede perder
  al reiniciar, así que configura Supabase.

Tabla en Supabase (ver supabase.sql):
  daily_records(fecha DATE PRIMARY KEY, rellenados_cantidad INT,
  rellenados_ingreso NUMERIC, nuevos_cantidad INT,
  nuevos_ingreso NUMERIC, notas TEXT)

Un registro por día: si ya existe uno para la fecha elegida,
al guardar se actualiza con los valores nuevos.
La fecha y el mes usan la hora de America/Mexico_City.
"""

import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

MESES_ES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]

DB_PATH = os.path.join(os.path.dirname(__file__), "ingresos.db")


def hoy_mexico():
    return datetime.now(ZoneInfo("America/Mexico_City")).date()


def get_supabase_client():
    try:
        url = st.secrets["SUPABASE_URL"]
        key = st.secrets["SUPABASE_KEY"]
    except Exception:
        return None
    if not url or not key:
        return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception as exc:
        st.warning(f"No se pudo conectar a Supabase, usando base local: {exc}")
        return None


SUPABASE = get_supabase_client()
USE_SUPABASE = SUPABASE is not None


# ---- SQLite (respaldo local) ----
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS daily_records (
            fecha TEXT PRIMARY KEY,
            rellenados_cantidad INTEGER NOT NULL DEFAULT 0,
            rellenados_ingreso REAL NOT NULL DEFAULT 0,
            nuevos_cantidad INTEGER NOT NULL DEFAULT 0,
            nuevos_ingreso REAL NOT NULL DEFAULT 0,
            notas TEXT NOT NULL DEFAULT ''
        )
        """
    )
    return conn


def save_record_sqlite(fecha, rellenados_cantidad, rellenados_ingreso,
                       nuevos_cantidad, nuevos_ingreso, notas):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO daily_records
                (fecha, rellenados_cantidad, rellenados_ingreso,
                 nuevos_cantidad, nuevos_ingreso, notas)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(fecha) DO UPDATE SET
                rellenados_cantidad = excluded.rellenados_cantidad,
                rellenados_ingreso = excluded.rellenados_ingreso,
                nuevos_cantidad = excluded.nuevos_cantidad,
                nuevos_ingreso = excluded.nuevos_ingreso,
                notas = excluded.notas
            """,
            (str(fecha), int(rellenados_cantidad), float(rellenados_ingreso),
             int(nuevos_cantidad), float(nuevos_ingreso), notas or ""),
        )
        conn.commit()
    finally:
        conn.close()


def load_records_sqlite():
    conn = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT * FROM daily_records ORDER BY fecha DESC", conn
        )
    finally:
        conn.close()
    return df


def delete_record_sqlite(fecha):
    conn = get_conn()
    try:
        conn.execute("DELETE FROM daily_records WHERE fecha = ?", (str(fecha),))
        conn.commit()
    finally:
        conn.close()


# ---- Supabase ----
def save_record_supabase(fecha, rellenados_cantidad, rellenados_ingreso,
                         nuevos_cantidad, nuevos_ingreso, notas):
    SUPABASE.table("daily_records").upsert({
        "fecha": str(fecha),
        "rellenados_cantidad": int(rellenados_cantidad),
        "rellenados_ingreso": float(rellenados_ingreso),
        "nuevos_cantidad": int(nuevos_cantidad),
        "nuevos_ingreso": float(nuevos_ingreso),
        "notas": notas or "",
    }).execute()


def load_records_supabase():
    res = SUPABASE.table("daily_records").select("*").order(
        "fecha", desc=True).execute()
    return pd.DataFrame(res.data or [])


def delete_record_supabase(fecha):
    SUPABASE.table("daily_records").delete().eq(
        "fecha", str(fecha)).execute()


# ---- Funciones comunes ----
def save_record(fecha, rellenados_cantidad, rellenados_ingreso,
                nuevos_cantidad, nuevos_ingreso, notas):
    if USE_SUPABASE:
        save_record_supabase(fecha, rellenados_cantidad, rellenados_ingreso,
                             nuevos_cantidad, nuevos_ingreso, notas)
    else:
        save_record_sqlite(fecha, rellenados_cantidad, rellenados_ingreso,
                           nuevos_cantidad, nuevos_ingreso, notas)


def load_records():
    df = load_records_supabase() if USE_SUPABASE else load_records_sqlite()
    if not df.empty:
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
        df["total"] = df["rellenados_ingreso"] + df["nuevos_ingreso"]
    return df


def delete_record(fecha):
    if USE_SUPABASE:
        delete_record_supabase(fecha)
    else:
        delete_record_sqlite(fecha)


def main():
    st.set_page_config(
        page_title="Ingresos por venta de garrafones",
        page_icon="💧",
        layout="centered",
    )
    st.title("💧 Ingresos por venta de garrafones")
    st.write(
        "Registra cada día lo que vendiste. Un registro por día: "
        "si ya hay uno para esa fecha, al guardar se actualiza."
    )
    if USE_SUPABASE:
        st.caption("Base de datos: Supabase (permanente y compartida)")
    else:
        st.caption(
            "Base de datos: local (SQLite). Configura SUPABASE_URL y "
            "SUPABASE_KEY en los Secrets de Streamlit para que los "
            "datos no se pierdan al reiniciar."
        )

    df = load_records()

    # Resumen del mes actual (hora de México)
    hoy = hoy_mexico()
    st.subheader(f"Resumen de {MESES_ES[hoy.month - 1]} {hoy.year}")
    if not df.empty:
        mes = df[
            (pd.to_datetime(df["fecha"]).dt.year == hoy.year)
            & (pd.to_datetime(df["fecha"]).dt.month == hoy.month)
        ]
    else:
        mes = df

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ingreso total del mes", f"${mes['total'].sum():,.2f}" if not mes.empty else "$0.00")
    col2.metric("Garrafones rellenados", int(mes["rellenados_cantidad"].sum()) if not mes.empty else 0)
    col3.metric("Garrafones nuevos", int(mes["nuevos_cantidad"].sum()) if not mes.empty else 0)
    col4.metric("Días registrados", len(mes))

    # Formulario diario
    st.subheader("Registrar día")
    with st.form("registro_diario"):
        fecha = st.date_input("Fecha", value=hoy)
        rellenados_cantidad = st.number_input(
            "Cantidad de garrafones rellenados", min_value=0, step=1, value=0
        )
        rellenados_ingreso = st.number_input(
            "Ingreso por garrafones rellenados ($)", min_value=0.0, step=1.0, value=0.0
        )
        nuevos_cantidad = st.number_input(
            "Cantidad de garrafones nuevos vendidos", min_value=0, step=1, value=0
        )
        nuevos_ingreso = st.number_input(
            "Ingreso por garrafones nuevos ($)", min_value=0.0, step=1.0, value=0.0
        )
        notas = st.text_area("Notas (opcional)", placeholder="Cliente, zona, etc.")
        total_dia = float(rellenados_ingreso) + float(nuevos_ingreso)
        st.write(f"**Total del día: ${total_dia:,.2f}**")
        guardar = st.form_submit_button("Guardar registro")

    if guardar:
        if not df.empty and fecha in set(df["fecha"]):
            st.info("Ya había un registro para esa fecha, se actualizó.")
        save_record(
            fecha, rellenados_cantidad, rellenados_ingreso,
            nuevos_cantidad, nuevos_ingreso, notas,
        )
        st.success(f"Registro del {fecha} guardado. Total: ${total_dia:,.2f}")
        st.rerun()

    # Gráfica últimos días
    st.subheader("Últimos días")
    df = load_records()
    if df.empty:
        st.info("Aún no hay registros. Guarda el primero arriba.")
    else:
        ultimos = df.sort_values("fecha").tail(14).copy()
        ultimos["fecha"] = pd.to_datetime(ultimos["fecha"])
        st.bar_chart(ultimos.set_index("fecha")["total"])
        st.dataframe(
            ultimos.sort_values("fecha", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Descargar historial en CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="ingresos_garrafones.csv",
            mime="text/csv",
        )

        # Eliminar un registro
        st.subheader("Eliminar un registro")
        fecha_borrar = st.selectbox(
            "Elige la fecha a eliminar",
            options=sorted(df["fecha"].tolist(), reverse=True),
        )
        if st.button("Eliminar registro", type="secondary"):
            delete_record(fecha_borrar)
            st.success(f"Registro del {fecha_borrar} eliminado.")
            st.rerun()


if __name__ == "__main__":
    main()
