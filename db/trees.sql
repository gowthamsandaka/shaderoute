CREATE TABLE IF NOT EXISTS routing_edge_hours_nocanopy
  (LIKE routing_edge_hours INCLUDING ALL);
CREATE TABLE IF NOT EXISTS routing_shadow_tiles_nocanopy
  (LIKE routing_shadow_tiles INCLUDING ALL);

CREATE OR REPLACE FUNCTION sr_summary_nocanopy(start_place text,end_place text,departure timestamptz)
RETURNS TABLE(
  variant text,walking_minutes double precision,sun_minutes double precision,
  shade_pct double precision,feels_like double precision,uv double precision,
  cloud double precision,weather_updated timestamptz,model_updated timestamptz
) LANGUAGE plpgsql STABLE SECURITY INVOKER SET search_path=public,pg_temp AS $$
BEGIN
  IF EXISTS (
    SELECT 1 FROM (VALUES('fastest'::text),('shade'::text)) v(variant)
    CROSS JOIN LATERAL sr_path(start_place,end_place,departure,v.variant) p
    LEFT JOIN routing_edge_hours_nocanopy h ON h.edge_id=p.edge_id
      AND h.date=(departure AT TIME ZONE 'Asia/Kolkata')::date
      AND h.hour_local=extract(hour FROM departure AT TIME ZONE 'Asia/Kolkata')::integer
    WHERE h.edge_id IS NULL
  ) THEN
    RAISE EXCEPTION 'No buildings-only shade cache for this date/hour; refresh the no-canopy model first';
  END IF;
  RETURN QUERY
    SELECT v.variant,sum(p.length_m)/80.0,sum(h.sun_m)/80.0,
      100.0*(1.0-sum(h.sun_m)/sum(p.length_m)),
      max(w.apparent_temperature),max(w.uv_index),max(w.cloud_cover),
      max(w.fetched_at),min(h.updated_at)
    FROM (VALUES('fastest'::text),('shade'::text)) v(variant)
    CROSS JOIN LATERAL sr_path(start_place,end_place,departure,v.variant) p
    JOIN routing_edge_hours_nocanopy h ON h.edge_id=p.edge_id
      AND h.date=(departure AT TIME ZONE 'Asia/Kolkata')::date
      AND h.hour_local=extract(hour FROM departure AT TIME ZONE 'Asia/Kolkata')::integer
    LEFT JOIN weather_hourly w ON w.scenario='live'
      AND w.ts=date_trunc('hour',departure AT TIME ZONE 'Asia/Kolkata') AT TIME ZONE 'Asia/Kolkata'
    GROUP BY v.variant;
END $$;

REVOKE ALL ON FUNCTION sr_summary_nocanopy(text,text,timestamptz) FROM PUBLIC;
GRANT SELECT ON routing_edge_hours_nocanopy,routing_shadow_tiles_nocanopy
  TO shaderoute_reader,shaderoute_refresh;
GRANT INSERT,UPDATE,DELETE ON routing_edge_hours_nocanopy,routing_shadow_tiles_nocanopy
  TO shaderoute_refresh;
GRANT EXECUTE ON FUNCTION sr_summary_nocanopy(text,text,timestamptz)
  TO shaderoute_reader,shaderoute_refresh;
