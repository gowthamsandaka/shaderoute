#!/usr/bin/env python3
"""Exercise the hosted refresh as its restricted role, never as the owner."""
import os

from migrate_neon import connection_details, read_settings
from shaderoute.cli import refresh_live

settings = read_settings()
details = connection_details(settings["NEON_DATABASE_URL"])
details.update(user="shaderoute_refresh", password=settings["NEON_REFRESH_PASSWORD"])
for key, suffix in (("host", "HOST"), ("port", "PORT"), ("dbname", "NAME"),
                    ("user", "USER"), ("password", "PASSWORD"), ("sslmode", "SSLMODE")):
    os.environ["DB_" + suffix] = str(details[key])
refresh_live()
print("PASS restricted hourly weather + daily graph refresh")
