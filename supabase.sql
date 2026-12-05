-- Tabla para la app Ingresos por venta de garrafones
-- Columnas: fecha, venta mostrador, venta domicilio, garrafón nuevo,
-- otro ingreso y gastos del día.
-- Ejecuta esto en Supabase: Dashboard del proyecto -> SQL Editor -> New query
-- Pega este archivo y pulsa Run.
-- Si la tabla daily_records ya existe con las columnas viejas
-- (solo fecha, venta_mostrador y gastos_dia), las tres columnas
-- nuevas se agregan con los ALTER TABLE de abajo, sin borrar datos.
-- (Solo si quieres empezar de cero, primero bórrala con:
-- drop table if exists public.daily_records;)

create table if not exists public.daily_records (
  fecha date primary key,
  venta_mostrador numeric not null default 0,
  venta_domicilio numeric not null default 0,
  garrafon_nuevo numeric not null default 0,
  otro_ingreso numeric not null default 0,
  gastos_dia numeric not null default 0
);

alter table public.daily_records
  add column if not exists venta_domicilio numeric not null default 0;
alter table public.daily_records
  add column if not exists garrafon_nuevo numeric not null default 0;
alter table public.daily_records
  add column if not exists otro_ingreso numeric not null default 0;

alter table public.daily_records enable row level security;

-- Permisos necesarios para que PostgREST (la API de Supabase)
-- pueda leer y escribir con la clave anon, además de las políticas RLS.
grant select, insert, update, delete on public.daily_records to anon, authenticated;

-- Políticas simples para una app compartida por enlace (sin login):
-- cualquiera con la clave anon puede leer, insertar, actualizar y borrar.
-- No uses la clave service_role en la app, solo la anon.
drop policy if exists "Lectura publica" on public.daily_records;
create policy "Lectura publica" on public.daily_records
  for select to anon using (true);

drop policy if exists "Insertar publico" on public.daily_records;
create policy "Insertar publico" on public.daily_records
  for insert to anon with check (true);

drop policy if exists "Actualizar publico" on public.daily_records;
create policy "Actualizar publico" on public.daily_records
  for update to anon using (true) with check (true);

drop policy if exists "Borrar publico" on public.daily_records;
create policy "Borrar publico" on public.daily_records
  for delete to anon using (true);

-- Tabla de precios: escala (texto) y precio (número).
create table if not exists public.precios (
  escala varchar,
  precio float
);

alter table public.precios enable row level security;

grant select, insert, update, delete on public.precios to anon, authenticated;

drop policy if exists "Lectura publica" on public.precios;
create policy "Lectura publica" on public.precios
  for select to anon using (true);

drop policy if exists "Insertar publico" on public.precios;
create policy "Insertar publico" on public.precios
  for insert to anon with check (true);

drop policy if exists "Actualizar publico" on public.precios;
create policy "Actualizar publico" on public.precios
  for update to anon using (true) with check (true);

drop policy if exists "Borrar publico" on public.precios;
create policy "Borrar publico" on public.precios
  for delete to anon using (true);
