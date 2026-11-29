Vector-Datenbank und API

Die verbindlichen Build-, Start- und Update-Befehle stehen im Projekt-README
(../README.md) unter „Lokalen Stack starten“. Alle Befehle aus dem Projektstamm
ausführen. Die Vector-API wird mit scripts/build_image.py gebaut und läuft
mit PostgreSQL im gemeinsamen Pod vectorpod.

Direkter Datenbankzugriff bei laufendem Stack:

Mit lokal installiertem PostgreSQL-Client auf dem Windows-Host:
psql -h 127.0.0.1 -p 5432 -U admin -d vector_db

Mit dem PostgreSQL-Client im Datenbankcontainer:
podman exec -it vectordb psql -U admin -d vector_db

Das Initialisierungsschema steht in Vector/init.sql. Backup und Restore
beschreibt das Projekt-README unter „Datenbankschema und Wiederherstellung“.
