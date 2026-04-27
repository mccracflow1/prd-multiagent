#!/bin/bash
# init-dbs.sh — Crea bases de datos adicionales en el contenedor PostgreSQL.
#
# Se monta en /docker-entrypoint-initdb.d/ y se ejecuta UNA VEZ cuando el
# volumen de datos está vacío (primer arranque).
#
# POSTGRES_DB (botsquad_studio) ya es creada por la imagen oficial.
# Este script crea la DB adicional para el checkpointer de LangGraph Grafo 0.

set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    SELECT 'CREATE DATABASE botsquad_grafo0'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'botsquad_grafo0')\gexec
    SELECT 'CREATE DATABASE botsquad_grafo1'
    WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'botsquad_grafo1')\gexec
EOSQL

echo "init-dbs.sh: botsquad_grafo0 y botsquad_grafo1 listas."
