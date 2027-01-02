CREATE OR REPLACE FUNCTION sr_refresh_leaderboard(max_places int DEFAULT 20, at_time timestamptz DEFAULT NULL)
RETURNS int LANGUAGE plpgsql AS $$
DECLARE
  dep timestamptz := coalesce(at_time, (((now() AT TIME ZONE 'Asia/Kolkata')::date + interval '12 hours') AT TIME ZONE 'Asia/Kolkata'));
  r record; n int := 0; written int;
BEGIN
  FOR r IN
    WITH p AS (SELECT id, name FROM routing_places ORDER BY name, id LIMIT max_places)
    SELECT a.id AS sid, a.name AS sname, b.id AS eid, b.name AS ename
    FROM p a CROSS JOIN p b WHERE a.id <> b.id
  LOOP
    INSERT INTO sr_leaderboard
    SELECT r.sid, r.sname, r.eid, r.ename,
           q.fast_walk, q.fast_sun, q.shade_walk, q.shade_sun, dep, now()
    FROM (
      SELECT max(walking_minutes) FILTER (WHERE variant='fastest') AS fast_walk,
             max(sun_minutes) FILTER (WHERE variant='fastest') AS fast_sun,
             max(walking_minutes) FILTER (WHERE variant='shade') AS shade_walk,
             max(sun_minutes) FILTER (WHERE variant='shade') AS shade_sun
      FROM sr_summary(r.sid,r.eid,dep)
    ) q WHERE q.fast_sun IS NOT NULL AND q.shade_sun IS NOT NULL
    ON CONFLICT (start_id,end_id) DO UPDATE SET
      fast_walk=EXCLUDED.fast_walk,fast_sun=EXCLUDED.fast_sun,
      shade_walk=EXCLUDED.shade_walk,shade_sun=EXCLUDED.shade_sun,
      computed_for=EXCLUDED.computed_for,computed_at=now();
    GET DIAGNOSTICS written=ROW_COUNT;
    IF written=0 THEN
      RAISE NOTICE 'no model for walk % -> %',r.sid,r.eid;
    ELSE
      n:=n+1;
    END IF;
  END LOOP;
  RETURN n;
END $$;

CREATE OR REPLACE FUNCTION sr_refresh_calendar(s text,e text,yr int DEFAULT NULL)
RETURNS int LANGUAGE plpgsql AS $$
DECLARE
  y int:=coalesce(yr,extract(year FROM now() AT TIME ZONE 'Asia/Kolkata')::int);
  m int; h int; n int:=0; written int; dep timestamptz;
BEGIN
  FOR m IN 1..12 LOOP
    FOR h IN 6..18 LOOP
      dep:=((make_date(y,m,21)+make_interval(hours=>h)) AT TIME ZONE 'Asia/Kolkata');
      INSERT INTO sr_calendar
      SELECT s,e,m,h,q.fast_sun,q.shade_sun,now()
      FROM (
        SELECT max(sun_minutes) FILTER (WHERE variant='fastest') AS fast_sun,
               max(sun_minutes) FILTER (WHERE variant='shade') AS shade_sun
        FROM sr_summary(s,e,dep)
      ) q WHERE q.fast_sun IS NOT NULL AND q.shade_sun IS NOT NULL
      ON CONFLICT (start_id,end_id,month,hour) DO UPDATE SET
        fast_sun=EXCLUDED.fast_sun,shade_sun=EXCLUDED.shade_sun,computed_at=now();
      GET DIAGNOSTICS written=ROW_COUNT;
      IF written=0 THEN
        RAISE NOTICE 'no model for month % hour %',m,h;
      ELSE
        n:=n+1;
      END IF;
    END LOOP;
  END LOOP;
  RETURN n;
END $$;

DELETE FROM sr_calendar WHERE fast_sun IS NULL OR shade_sun IS NULL;

CREATE OR REPLACE VIEW sr_leaderboard_ranked AS
SELECT *,fast_sun-shade_sun AS sun_avoided,shade_walk-fast_walk AS extra_walk
FROM sr_leaderboard
WHERE fast_sun IS NOT NULL AND shade_sun IS NOT NULL
  AND shade_walk<=fast_walk*1.25
  AND shade_walk-fast_walk<=5
  AND fast_sun-shade_sun>=0.5
ORDER BY fast_sun-shade_sun DESC;

GRANT SELECT ON sr_leaderboard,sr_calendar,sr_leaderboard_ranked
  TO shaderoute_reader,shaderoute_refresh;
GRANT INSERT,UPDATE,DELETE ON sr_leaderboard,sr_calendar TO shaderoute_refresh;
GRANT EXECUTE ON FUNCTION sr_refresh_calendar(text,text,int),
  sr_refresh_leaderboard(int,timestamptz) TO shaderoute_refresh;
