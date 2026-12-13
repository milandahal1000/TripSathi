#!/bin/sh
set -eu
psql --username postgres --dbname tripsathi --set ON_ERROR_STOP=1 <<'SQL'
\getenv password APP_DB_PASSWORD
CREATE ROLE tripsathi LOGIN PASSWORD :'password';
GRANT CONNECT ON DATABASE tripsathi TO tripsathi;
SQL
