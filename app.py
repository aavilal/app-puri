"""Ingresos por venta de garrafones - App en Streamlit con Supabase.

Primera pantalla: el encargado de la planta mete los ingresos
por venta y los gastos del día, y le da Guardar para registrar
esos datos en la base de datos.

Campos por registro: fecha, venta mostrador y gastos del día.

Base de datos:
- Si en Streamlit Cloud configuras los Secrets SUPABASE_URL y
  SUPABASE_KEY, la app guarda en Supabase (Postgres). Esa es la
  base permanente y compartida: todos los que entren con el enlace
  ven y guardan en la misma tabla.
- Si no hay Secrets, usa un archivo local ingresos.db (SQLite)
  como respaldo. En Streamlit Cloud ese archivo se puede perder
  al reiniciar, así que configura Supabase.

Tabla en Supabase (ver supabase.sql):
  daily_records(fecha DATE PRIMARY KEY, venta_mostrador NUMERIC,
  gastos_dia NUMERIC)

Un registro por día: si ya existe uno para la fecha elegida,
al guardar se actualiza con los valores nuevos.
La fecha usa la hora de America/Mexico_City.
"""

import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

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
            venta_mostrador REAL NOT NULL DEFAULT 0,
            gastos_dia REAL NOT NULL DEFAULT 0
        )
        """
    )
    return conn


def save_record_sqlite(fecha, venta_mostrador, gastos_dia):
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO daily_records (fecha, venta_mostrador, gastos_dia)
            VALUES (?, ?, ?)
            ON CONFLICT(fecha) DO UPDATE SET
                venta_mostrador = excluded.venta_mostrador,
                gastos_dia = excluded.gastos_dia
            """,
            (str(fecha), float(venta_mostrador), float(gastos_dia)),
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
def save_record_supabase(fecha, venta_mostrador, gastos_dia):
    SUPABASE.table("daily_records").upsert({
        "fecha": str(fecha),
        "venta_mostrador": float(venta_mostrador),
        "gastos_dia": float(gastos_dia),
    }).execute()


def load_records_supabase():
    res = SUPABASE.table("daily_records").select("*").order(
        "fecha", desc=True).execute()
    return pd.DataFrame(res.data or [])


def delete_record_supabase(fecha):
    SUPABASE.table("daily_records").delete().eq(
        "fecha", str(fecha)).execute()


# ---- Funciones comunes ----
def save_record(fecha, venta_mostrador, gastos_dia):
    if USE_SUPABASE:
        save_record_supabase(fecha, venta_mostrador, gastos_dia)
    else:
        save_record_sqlite(fecha, venta_mostrador, gastos_dia)


def load_records():
    df = load_records_supabase() if USE_SUPABASE else load_records_sqlite()
    if not df.empty:
        df["fecha"] = pd.to_datetime(df["fecha"]).dt.date
        if "gastos_dia" not in df.columns:
            df["gastos_dia"] = 0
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
        "Registra cada día la venta y los gastos. Un registro por día: "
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
    hoy = hoy_mexico()

    # Formulario diario: fecha, ingresos por venta y gastos del día
    st.subheader("Registrar día")
    with st.form("registro_diario"):
        fecha = st.date_input("Fecha", value=hoy)
        venta_mostrador = st.number_input(
            "Venta mostrador ($)", min_value=0.0, step=1.0, value=0.0
        )
        gastos_dia = st.number_input(
            "Gastos del día ($)", min_value=0.0, step=1.0, value=0.0
        )
        guardar = st.form_submit_button("Guardar registro")

    if guardar:
        if not df.empty and fecha in set(df["fecha"]):
            st.info("Ya había un registro para esa fecha, se actualizó.")
        save_record(fecha, venta_mostrador, gastos_dia)
        st.success(
            f"Registro del {fecha} guardado. "
            f"Venta: ${venta_mostrador:,.2f} - "
            f"Gastos: ${gastos_dia:,.2f}"
        )
        st.rerun()

    # Historial
    st.subheader("Últimos días")
    df = load_records()
    if df.empty:
        st.info("Aún no hay registros. Guarda el primero arriba.")
    else:
        ultimos = df.sort_values("fecha").tail(14).copy()
        ultimos["fecha"] = pd.to_datetime(ultimos["fecha"])
        st.bar_chart(ultimos.set_index("fecha")["venta_mostrador"])
        st.dataframe(
            ultimos[["fecha", "venta_mostrador", "gastos_dia"]].sort_values("fecha", ascending=False),
            use_container_width=True,
            hide_index=True,
        )
        st.download_button(
            "Descargar historial en CSV",
            data=df[["fecha", "venta_mostrador", "gastos_dia"]].to_csv(index=False).encode("utf-8"),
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
