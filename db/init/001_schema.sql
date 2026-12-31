CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE IF NOT EXISTS routes (
  route_id text PRIMARY KEY, trip_id text NOT NULL, name text NOT NULL,
  from_label text NOT NULL, to_label text NOT NULL,
  variant text NOT NULL CHECK (variant IN ('fastest', 'shade')),
  length_m double precision NOT NULL, walking_minutes double precision NOT NULL,
  geom geometry(LineString, 4326) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS routes_trip_variant_idx ON routes (trip_id, variant);
CREATE INDEX IF NOT EXISTS routes_geom_idx ON routes USING gist (geom);
CREATE TABLE IF NOT EXISTS route_points (
  route_id text NOT NULL REFERENCES routes(route_id) ON DELETE CASCADE,
  seq integer NOT NULL, lat double precision NOT NULL, lon double precision NOT NULL,
  geom geometry(Point, 4326) NOT NULL, PRIMARY KEY (route_id, seq)
);
CREATE INDEX IF NOT EXISTS route_points_geom_idx ON route_points USING gist (geom);
CREATE TABLE IF NOT EXISTS weather_hourly (
  scenario text NOT NULL CHECK (scenario IN ('live', 'summer_replay')),
  ts timestamptz NOT NULL, temperature double precision,
  apparent_temperature double precision, relative_humidity double precision,
  cloud_cover double precision, shortwave_radiation double precision,
  uv_index double precision, source text NOT NULL, fetched_at timestamptz NOT NULL,
  PRIMARY KEY (scenario, ts)
);
CREATE TABLE IF NOT EXISTS route_hour_summary (
  route_id text NOT NULL REFERENCES routes(route_id) ON DELETE CASCADE,
  trip_id text NOT NULL, variant text NOT NULL,
  scenario text NOT NULL CHECK (scenario IN ('live', 'summer_replay')),
  date date NOT NULL, hour_local integer NOT NULL CHECK (hour_local BETWEEN 6 AND 18),
  shade_fraction double precision NOT NULL CHECK (shade_fraction BETWEEN 0 AND 1),
  walking_minutes double precision NOT NULL, sun_minutes double precision NOT NULL,
  heat_sun_minutes double precision NOT NULL, temperature double precision,
  apparent_temperature double precision, cloud_cover double precision,
  uv_index double precision, sun_elevation double precision NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (route_id, scenario, date, hour_local)
);
CREATE INDEX IF NOT EXISTS route_summary_trip_idx ON route_hour_summary (trip_id, scenario, date, hour_local);
CREATE TABLE IF NOT EXISTS point_shade (
  route_id text NOT NULL REFERENCES routes(route_id) ON DELETE CASCADE,
  seq integer NOT NULL, scenario text NOT NULL CHECK (scenario IN ('live', 'summer_replay')),
  date date NOT NULL, hour_local integer NOT NULL CHECK (hour_local BETWEEN 6 AND 18),
  shaded boolean NOT NULL,
  PRIMARY KEY (route_id, seq, scenario, date, hour_local),
  FOREIGN KEY (route_id, seq) REFERENCES route_points(route_id, seq) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS sources (
  name text PRIMARY KEY, url text NOT NULL, license text NOT NULL,
  attribution text NOT NULL, data_date text, fetched_at timestamptz,
  notes text NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS coverage (
  metric text PRIMARY KEY, value double precision NOT NULL,
  notes text NOT NULL DEFAULT '', measured_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS pipeline_runs (
  run_id bigserial PRIMARY KEY, job text NOT NULL, started_at timestamptz NOT NULL,
  finished_at timestamptz, status text NOT NULL CHECK (status IN ('running', 'success', 'failure')),
  rows bigint, message text NOT NULL DEFAULT ''
);
GRANT USAGE ON SCHEMA public TO shaderoute_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO shaderoute_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO shaderoute_reader;
