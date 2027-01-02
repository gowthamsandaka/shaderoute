CREATE EXTENSION IF NOT EXISTS pgrouting;

CREATE TABLE IF NOT EXISTS routing_nodes (
  id bigint PRIMARY KEY,
  geom geometry(Point,4326) NOT NULL
);
CREATE TABLE IF NOT EXISTS routing_edges (
  id bigint PRIMARY KEY,
  source bigint NOT NULL REFERENCES routing_nodes(id),
  target bigint NOT NULL REFERENCES routing_nodes(id),
  length_m double precision NOT NULL CHECK(length_m > 0),
  geom geometry(LineString,4326) NOT NULL,
  samples jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS routing_edges_geom_idx ON routing_edges USING gist(geom);
CREATE TABLE IF NOT EXISTS routing_places (
  id text PRIMARY KEY,
  name text NOT NULL,
  category text NOT NULL,
  node_id bigint NOT NULL REFERENCES routing_nodes(id),
  snap_m double precision NOT NULL,
  geom geometry(Point,4326) NOT NULL
);
CREATE TABLE IF NOT EXISTS routing_coverage (
  id integer PRIMARY KEY CHECK(id=1),
  geom geometry(Polygon,4326) NOT NULL
);
CREATE TABLE IF NOT EXISTS routing_edge_hours (
  edge_id bigint NOT NULL REFERENCES routing_edges(id),
  date date NOT NULL,
  hour_local integer NOT NULL CHECK(hour_local BETWEEN 0 AND 23),
  sun_m double precision NOT NULL CHECK(sun_m >= 0),
  shade_bits text NOT NULL CHECK(shade_bits ~ '^[01]+$'),
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(edge_id,date,hour_local)
);
CREATE TABLE IF NOT EXISTS routing_buildings (
  id bigint PRIMARY KEY,
  height_m double precision NOT NULL,
  geom geometry(Geometry,4326) NOT NULL
);
CREATE INDEX IF NOT EXISTS routing_buildings_geom_idx ON routing_buildings USING gist(geom);
CREATE TABLE IF NOT EXISTS routing_shadow_tiles (
  date date NOT NULL,
  hour_local integer NOT NULL CHECK(hour_local IN(8,12,16)),
  tile_x integer NOT NULL,
  tile_y integer NOT NULL,
  geom geometry(Polygon,4326) NOT NULL,
  width integer NOT NULL,
  height integer NOT NULL,
  bits text NOT NULL,
  azimuth double precision NOT NULL,
  elevation double precision NOT NULL,
  PRIMARY KEY(date,hour_local,tile_x,tile_y)
);
CREATE INDEX IF NOT EXISTS routing_shadow_tiles_geom_idx ON routing_shadow_tiles USING gist(geom);

CREATE OR REPLACE FUNCTION sr_path(
  start_place text,end_place text,departure timestamptz,route_variant text
) RETURNS TABLE(
  ordinal integer,edge_id bigint,length_m double precision,sun_m double precision,
  shade_bits text,samples jsonb
) LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path=public,pg_temp AS $$
DECLARE
  origin bigint;
  destination bigint;
  local_day date := (departure AT TIME ZONE 'Asia/Kolkata')::date;
  local_hour integer := extract(hour FROM departure AT TIME ZONE 'Asia/Kolkata')::integer;
  edge_sql text;
BEGIN
  IF route_variant NOT IN ('fastest','shade') THEN
    RAISE EXCEPTION 'Unknown route variant';
  END IF;
  SELECT node_id INTO origin FROM routing_places WHERE id=start_place;
  SELECT node_id INTO destination FROM routing_places WHERE id=end_place;
  IF origin IS NULL OR destination IS NULL THEN
    RAISE EXCEPTION 'Choose named places inside the displayed model coverage';
  END IF;
  IF origin=destination THEN
    RAISE EXCEPTION 'Start and end must be different walking-network locations';
  END IF;
  IF NOT EXISTS(SELECT 1 FROM routing_edge_hours WHERE date=local_day AND hour_local=local_hour) THEN
    RAISE EXCEPTION 'No shade model for this date/hour; supported history is the last two days';
  END IF;
  edge_sql := format(
    'SELECT e.id,e.source,e.target,%s AS cost,-1::float8 AS reverse_cost
     FROM routing_edges e JOIN routing_edge_hours h ON h.edge_id=e.id
     WHERE h.date=%L::date AND h.hour_local=%s ORDER BY e.id',
    CASE WHEN route_variant='fastest' THEN 'e.length_m'
         ELSE 'h.sun_m + e.length_m * 0.000001' END,local_day,local_hour);
  RETURN QUERY
    SELECT p.path_seq::integer,e.id,e.length_m,h.sun_m,h.shade_bits,e.samples
    FROM pgr_dijkstra(edge_sql,origin,destination,true) p
    JOIN routing_edges e ON e.id=p.edge
    JOIN routing_edge_hours h ON h.edge_id=e.id AND h.date=local_day AND h.hour_local=local_hour
    ORDER BY p.path_seq;
  IF NOT FOUND THEN
    RAISE EXCEPTION 'No connected walking route between these places in the model coverage';
  END IF;
END $$;

CREATE OR REPLACE FUNCTION sr_summary(start_place text,end_place text,departure timestamptz)
RETURNS TABLE(
  variant text,walking_minutes double precision,sun_minutes double precision,
  shade_pct double precision,feels_like double precision,uv double precision,
  cloud double precision,weather_updated timestamptz,model_updated timestamptz
) LANGUAGE sql STABLE SECURITY INVOKER SET search_path=public,pg_temp AS $$
  SELECT v.variant,sum(p.length_m)/80.0,sum(p.sun_m)/80.0,
    100.0*(1.0-sum(p.sun_m)/sum(p.length_m)),
    max(w.apparent_temperature),max(w.uv_index),max(w.cloud_cover),
    max(w.fetched_at),min(h.updated_at)
  FROM (VALUES('fastest'::text),('shade'::text)) v(variant)
  CROSS JOIN LATERAL sr_path(start_place,end_place,departure,v.variant) p
  JOIN routing_edge_hours h ON h.edge_id=p.edge_id
    AND h.date=(departure AT TIME ZONE 'Asia/Kolkata')::date
    AND h.hour_local=extract(hour FROM departure AT TIME ZONE 'Asia/Kolkata')::integer
  LEFT JOIN weather_hourly w ON w.scenario='live'
    AND w.ts=date_trunc('hour',departure AT TIME ZONE 'Asia/Kolkata') AT TIME ZONE 'Asia/Kolkata'
  GROUP BY v.variant
$$;

CREATE OR REPLACE FUNCTION sr_payload(start_place text,end_place text,departure timestamptz)
RETURNS jsonb LANGUAGE sql STABLE SECURITY INVOKER SET search_path=public,pg_temp AS $$
  WITH paths AS (
    SELECT v.variant,p.*,
      coalesce(sum(p.length_m) OVER(PARTITION BY v.variant ORDER BY p.ordinal
        ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),0) AS offset_m
    FROM (VALUES('fastest'::text),('shade'::text)) v(variant)
    CROSS JOIN LATERAL sr_path(start_place,end_place,departure,v.variant) p
  ), points AS (
    SELECT p.variant,p.ordinal,s.n,
      jsonb_build_array(s.value->0,s.value->1,p.offset_m+(s.value->>2)::float8,
        substring(p.shade_bits FROM s.n::integer FOR 1)::integer) AS point
    FROM paths p CROSS JOIN LATERAL jsonb_array_elements(p.samples) WITH ORDINALITY s(value,n)
  ), variants AS (
    SELECT variant,jsonb_agg(point ORDER BY ordinal,n) AS points FROM points GROUP BY variant
  )
  SELECT jsonb_build_object(
    'start',(SELECT jsonb_build_object('name',p.name,'coordinate',jsonb_build_array(ST_X(n.geom),ST_Y(n.geom)),'snap_m',p.snap_m) FROM routing_places p JOIN routing_nodes n ON n.id=p.node_id WHERE p.id=start_place),
    'end',(SELECT jsonb_build_object('name',p.name,'coordinate',jsonb_build_array(ST_X(n.geom),ST_Y(n.geom)),'snap_m',p.snap_m) FROM routing_places p JOIN routing_nodes n ON n.id=p.node_id WHERE p.id=end_place),
    'departure',to_char(departure AT TIME ZONE 'Asia/Kolkata','DD Mon YYYY HH24:00'),
    'coverage',(SELECT ST_AsGeoJSON(geom,6)::jsonb FROM routing_coverage WHERE id=1),
    'routes',(SELECT jsonb_agg(jsonb_build_object('variant',variant,'points',points)) FROM variants),
    'summary',(SELECT jsonb_agg(to_jsonb(s)) FROM sr_summary(start_place,end_place,departure) s)
  )
$$;

CREATE OR REPLACE FUNCTION sr_shadow_payload(start_place text,end_place text,departure timestamptz)
RETURNS jsonb LANGUAGE sql STABLE SECURITY INVOKER SET search_path=public,pg_temp AS $$
  WITH street AS (
    SELECT p.edge_id,e.geom FROM sr_path(start_place,end_place,departure,'fastest') p
    JOIN routing_edges e ON e.id=p.edge_id ORDER BY p.sun_m DESC,p.length_m DESC,p.ordinal LIMIT 1
  ), chosen AS (
    SELECT t.tile_x,t.tile_y FROM routing_shadow_tiles t,street s
    WHERE t.date=(departure AT TIME ZONE 'Asia/Kolkata')::date AND t.hour_local=12
      AND ST_Covers(t.geom,ST_LineInterpolatePoint(s.geom,0.5))
    ORDER BY t.tile_x,t.tile_y LIMIT 1
  ), frames AS (
    SELECT t.* FROM routing_shadow_tiles t JOIN chosen c USING(tile_x,tile_y)
    WHERE t.date=(departure AT TIME ZONE 'Asia/Kolkata')::date ORDER BY t.hour_local
  ), buildings AS (
    SELECT b.* FROM routing_buildings b
    WHERE ST_Intersects(b.geom,(SELECT geom FROM frames LIMIT 1))
    ORDER BY b.id LIMIT 150
  )
  SELECT jsonb_build_object(
    'edge_id',(SELECT edge_id FROM street),
    'street',(SELECT ST_AsGeoJSON(geom,7)::jsonb FROM street),
    'bounds',(SELECT jsonb_build_array(ST_XMin(geom::box3d),ST_YMin(geom::box3d),
      ST_XMax(geom::box3d),ST_YMax(geom::box3d)) FROM frames LIMIT 1),
    'frames',(SELECT jsonb_agg(jsonb_build_object('hour',hour_local,'width',width,'height',height,
      'bits',bits,'azimuth',azimuth,'elevation',elevation) ORDER BY hour_local) FROM frames),
    'buildings',(SELECT coalesce(jsonb_agg(jsonb_build_object('id',id,'height',height_m,
      'geometry',ST_AsGeoJSON(geom,7)::jsonb)),'[]'::jsonb) FROM buildings)
  )
$$;

CREATE OR REPLACE FUNCTION sr_map_payload(start_place text,end_place text,departure timestamptz)
RETURNS jsonb LANGUAGE sql STABLE SECURITY INVOKER SET search_path=public,pg_temp AS $$
  WITH paths AS (
    SELECT e.geom FROM (VALUES('fastest'::text),('shade'::text)) v(variant)
    CROSS JOIN LATERAL sr_path(start_place,end_place,departure,v.variant) p
    JOIN routing_edges e ON e.id=p.edge_id
  ), bounds AS (
    SELECT ST_Transform(ST_Expand(ST_Envelope(ST_Transform(ST_Collect(geom),3857)),150),4326) AS geom FROM paths
  ), nearby_edges AS (
    SELECT e.geom FROM routing_edges e,bounds b WHERE ST_Intersects(e.geom,b.geom) ORDER BY e.id LIMIT 900
  ), nearby_buildings AS (
    SELECT r.id,r.geom FROM routing_buildings r,bounds b WHERE ST_Intersects(r.geom,b.geom) ORDER BY r.id LIMIT 250
  )
  SELECT sr_payload(start_place,end_place,departure)||jsonb_build_object(
    'network',(SELECT jsonb_agg((ST_AsGeoJSON(geom,6)::jsonb)->'coordinates') FROM nearby_edges),
    'buildings',(SELECT coalesce(jsonb_agg(jsonb_build_object('type','Feature',
      'properties',jsonb_build_object('name','Building '||id),'geometry',ST_AsGeoJSON(geom,6)::jsonb)),'[]'::jsonb) FROM nearby_buildings)
  )
$$;

REVOKE ALL ON FUNCTION sr_path(text,text,timestamptz,text) FROM PUBLIC;
REVOKE ALL ON FUNCTION sr_summary(text,text,timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION sr_payload(text,text,timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION sr_shadow_payload(text,text,timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION sr_map_payload(text,text,timestamptz) FROM PUBLIC;
GRANT SELECT ON routing_nodes,routing_edges,routing_places,routing_coverage,
  routing_edge_hours,routing_buildings,routing_shadow_tiles TO shaderoute_reader,shaderoute_refresh;
GRANT EXECUTE ON FUNCTION sr_path(text,text,timestamptz,text),
  sr_summary(text,text,timestamptz),sr_payload(text,text,timestamptz),
  sr_shadow_payload(text,text,timestamptz),sr_map_payload(text,text,timestamptz) TO shaderoute_reader,shaderoute_refresh;
GRANT INSERT,UPDATE,DELETE ON routing_edge_hours,routing_shadow_tiles TO shaderoute_refresh;
