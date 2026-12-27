# Römer-RAG

Das RAG-System dient dazu, unterschiedliche Parameter und Strategien für Retrieval Augmented Generation experimentell zu untersuchen und ihre Ergebnisse zu vergleichen. Texte zur römischen Geschichte bilden den Beispielkorpus. Der Experimentator importiert Texte, variiert Verarbeitung und Modelle, stellt Fragen und beurteilt die gefundenen Textstellen, generierten Antworten und verfügbaren Metriken.

Das System unterstützt folgende Aufgaben:

- Texte in Chunks zerlegen, optional mit Keywords anreichern, Embeddings erzeugen und zusammen mit dem Quelltext speichern.
- Importvarianten über Set-Kennungen auswählen und Retrieval mit unterschiedlichen Suchparametern untersuchen.
- Antworten aus gefundenen Textabschnitten generieren und Quell-Chunk-IDs sowie Generierungsmetriken ausgeben.
- Modelle und Reranking über lokale Werkzeuge beziehungsweise HTTP-Schnittstellen erproben. Die RAG-API kann den optionalen Reranker aufrufen.


Änderungen und Ausrollnachweise stehen im [Changelog](changelog.md). Diese README beschreibt Einrichtung, Bedienung und aktuellen Schnittstellenvertrag.

Die arc42-Dokumentation beginnt mit [Einführung und Zielen](docs/1-einfuehrung-und-ziele.md), [Randbedingungen](docs/2-randbedingungen.md) und [Kontextabgrenzung](docs/3-kontextabgrenzung.md).


## License

The original software of this project is licensed under the Apache License 2.0.

Public domain literary texts included as sample data are excluded from this license and retain their public domain status.

See `LICENSE`, `NOTICE`, and `THIRD_PARTY_NOTICES.md` for details.

## Voraussetzungen

- Podman mit laufender Podman-Machine (unter Windows)
- Python für Import- und Analysewerkzeuge
- Ollama, falls lokale Sprach- oder Embedding-Modelle verwendet werden

**IPv6 und `localhost` unter Windows.** Python kann `localhost` zuerst zu `::1` auflösen. Ist der veröffentlichte Podman-Port der Vector-API nur über IPv4 erreichbar, wartet Python auf die Ablehnung der IPv6-Verbindung, bevor es `127.0.0.1` versucht. In der lokalen Messung kostete das rund zwei Sekunden pro Verbindungsversuch. Der Standard `127.0.0.1` verbindet sich direkt über IPv4. Für einen anderen Host oder Port lässt sich `IMPORT_VECTOR_URL` weiterhin setzen. Die Windows-Beispiele fuer Vector-API, RAG-API und Reranker sowie die HTTP-Aufrufe an den Podman-Teststack verwenden daher ebenfalls `127.0.0.1`.

## Lokalen Stack starten

Der lokale Stack läuft im Pod `vectorpod`. Seine veröffentlichten Ports sind an IPv4-Loopback gebunden. Einen bereits eingerichteten Stack mit `podman pod start vectorpod` starten. Für einen bestehenden Pod die Portzuordnungen mit `podman pod inspect vectorpod` prüfen. Hat er abweichende Bindungen oder fehlt ein benötigter Port, den Pod nach Sicherung unter demselben Namen neu anlegen und `pgvector-data` wieder einbinden. Ein Neustart allein übernimmt keine neuen Portzuordnungen.

Die folgenden Einrichtungsbefehle gelten für PowerShell im Projektstamm. Bereits vorhandene Container nicht erneut unter denselben Namen anlegen. PostgreSQL/pgvector, Vector-API und RAG-API laufen mit Podman; Ollama läuft als Windows-Hintergrund-App. Der Reranker wird optional durch die RAG-API aufgerufen. PostgreSQL-Daten bleiben im Named Volume erhalten; Ollama verwaltet seine Modelle separat im Windows-Benutzerprofil. Eine GPU ist für den Grundbetrieb nicht erforderlich.

### Externen Modelldienst Ollama auf Windows vorbereiten

Ollama installieren und einmalig die dauerhafte Netzwerkbindung für den Benutzer setzen:

```powershell
[Environment]::SetEnvironmentVariable("OLLAMA_HOST", "0.0.0.0:11434", "User")
```

Ollama danach über das Tray-Menü beenden und aus dem Startmenü neu starten. Modelle bereitstellen:

```powershell
ollama pull snowflake-arctic-embed2
ollama pull gemma4:e4b
# Zusätzlich für den Import mit Keyword-Anreicherung:
ollama pull gemma3:4b
```

Die Beispielbindung nimmt Verbindungen auf allen IPv4-Schnittstellen an. Der Betreiber des externen Modelldienstes legt die Firewall-Freigaben fest. Für den Beispielaufbau benötigen der Windows-Host und die Podman-Machine Zugriff auf Ollama. Die LAN-Prüfung für TS-18 betrifft die veröffentlichten Podman-Ports des Projektstacks. Die [Laufzeitsicht](docs/6-laufzeitsicht.md) erklärt die Netzwerkgrenze und die automatische Endpunktauswahl.

### Images bauen

```powershell
podman machine start
podman build -t vectordb:local -f Vector/Dockerfile Vector
python scripts/build_image.py vectorapi --tag vectorapi:local
python scripts/build_image.py rag-api --tag rag-api:local
# Optional:
python scripts/build_image.py reranker --tag reranker:local
```

Die API-Images werden mit `scripts/build_image.py` aus einem temporären Build-Kontext im Docker-Imageformat gebaut. Das Format speichert den `HEALTHCHECK` im Image. Das Skript kopiert die pro Dienst aufgelisteten Quelldateien und die benötigten Dateien aus `rag_common`. Neue Laufzeitdateien müssen in der Eingabeliste des Skripts ergänzt werden. Der temporäre Kontext wird auch bei Buildfehlern entfernt. Für den laufenden Stack gilt der [Update-Ablauf](#laufende-api-images-aktualisieren).

### Laufende API-Images aktualisieren

```powershell
.\scripts\update-api-images.ps1
```

Das Skript erwartet `vectordb` und eine laufende `vector-api` im Pod `vectorpod`. Es aktualisiert auch `rag-api` und `reranker`, wenn sie dort laufen. Es ruft aktuelle Basisimages ab, baut die Zielimages neu und testet sie in einem separaten Pod mit eigener Datenbank. Läuft die RAG-API, benötigt der Testlauf die unten beschriebenen Ollama-Modelle. Bei erfolgreichen Tests setzt das Skript dieselben Images mit den bisherigen Startoptionen ein. Während des Wechsels sind die betroffenen APIs kurzzeitig nicht erreichbar. Nach erfolgreicher Live-Prüfung entfernt das Skript die gestoppten Vorgängercontainer und gibt ihre Image-IDs aus. Mit `-TestOnly` endet der Lauf nach den Integrationstests. PostgreSQL und sein Bestandsvolume sind vom Rollout ausgenommen.

Jeder erfolgreiche Testlauf speichert die vollständigen Image-IDs unter `artifacts/tested-api-images/` und gibt eine Freigabe-ID aus. Neue Freigabe-IDs und Image-Tags verwenden denselben UTC-Zeitstempel vom Beginn des Laufs. `update-2026-11-28T16-45-12.345Z` steht beispielsweise für den 28. November 2026 um 16:45:12,345 UTC. Die bisherigen zwölfstelligen hexadezimalen Freigabe-IDs werden weiterhin akzeptiert. Für einen späteren Rollout den ausgegebenen Aufruf verwenden.

```powershell
.\scripts\update-api-images.ps1 -TestOnly
.\scripts\update-api-images.ps1 -DeployTested $freigabeId
```

`-DeployTested` verwendet die lokal vorhandenen Images der Freigabe ohne Neubau oder erneuten Integrationstest. Die Freigabe muss dieselben API-Dienste umfassen, die beim Rollout laufen. Beide Rollout-Wege prüfen den Dienststatus, die Chunk-Anzahl und Embedding-Sets sowie bei laufenden Diensten Reranking und eine RAG-Anfrage mit `phi3:mini` gegen `snowflake-arctic-embed2-v2`. Die Prüfungen verwenden die Standardports 5500, 5600 und 5000. Bei einem Fehler stellt das Skript die bisherigen API-Container wieder her.

### Monitoring-Pod starten

Das [Startskript](scripts/start-monitoring.ps1) startet Grafana, Tempo, Loki und Alloy. Podman prüft Grafana über `/api/health` und Tempo über `/ready`. Die drei API-Images enthalten OpenTelemetry für Traces. Für die Logsuche liest Alloy die JSON-Zeilen der API-Container aus dem Journal der Podman-Machine. Die Container verwenden dazu den Logtreiber `journald`.

```powershell
.\scripts\start-monitoring.ps1
$ragPodNetwork = @('--network', 'rag-monitoring')
$env:OTEL_EXPORTER_OTLP_TRACES_ENDPOINT = 'http://rag-tempo:4318/v1/traces'
```

Danach den fachlichen Stack mit den folgenden Startbefehlen in derselben PowerShell-Sitzung anlegen. Ohne Monitoring sind `$ragPodNetwork` und `OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` nicht gesetzt. Ein wiederholter Start des Monitoring-Pods verwendet die Volumes `tempo-data`, `grafana-data`, `loki-data` und `alloy-data` weiter. Beim ersten Ergänzen von Loki lädt das Skript ein bereits laufendes Grafana mit einem Neustart neu, damit die Datenquelle provisioniert wird. Grafana ist unter <http://127.0.0.1:3000> erreichbar. Beim ersten Anmelden lautet der Standardzugang `admin` / `admin`. Grafana fordert zum Ändern des Passworts auf.

Für einen vorhandenen Bridge-Pod zunächst dessen Infrastrukturcontainer an das Monitoring-Netz anschließen und anschließend die APIs aktualisieren:

```powershell
$infra = podman pod inspect --format '{{.InfraContainerID}}' vectorpod
podman network connect rag-monitoring $infra
.\scripts\update-api-images.ps1 -Monitoring
```

Wenn Podman beim Verbinden den Netzwerkmodus `pasta` ablehnt, den bisherigen `vectorpod` nach Sicherung der Startparameter und der Datenbank mit `--network rag-monitoring` neu anlegen. Das vorhandene Volume `pgvector-data` wieder einbinden. Wenn der Pod bereits mit `rag-monitoring` verbunden ist, genügt die API-Aktualisierung.

Im Bridge-Netz kann die automatische Ollama-Ermittlung am Podman-Gateway enden. Falls erforderlich, mit `podman machine ssh -- ip route show default` die Windows-Adresse aus Sicht der Podman-Machine ermitteln, ihre Erreichbarkeit vom Container aus prüfen und `$env:OLLAMA_BASE_URL` vor dem Erstellen der RAG-API auf die erreichbare URL setzen. Für Integrationstests aus dem Test-Pod dieselbe Container-URL über `$env:OLLAMA_CONTAINER_URL` angeben.

#### Anfrage in Grafana verfolgen

```powershell
$requestId = 'frage-' + [guid]::NewGuid().ToString('N')
$body = @{ query = 'Wer war Hannibal?'; top_k = 2 } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5600/process -Method Post `
    -Headers @{ 'X-Request-ID' = $requestId } -ContentType 'application/json' -Body $body -TimeoutSec 1200
$requestId
```

Die Anfrage benötigt mindestens einen Treffer im gewählten Embedding-Set. Für den gezeigten Aufruf muss der Reranker laufen. Ohne Reranker `top_k = 0` verwenden. In Grafana **Explore**, Datenquelle **Tempo**, Modus **TraceQL** öffnen und mit `{ span.rag.request.id = "frage-..." }` nach der ausgegebenen ID suchen. Die Trace-Zeitachse zeigt die Verarbeitungsschritte und die HTTP-Spans.

Für die JSON-Logs derselben Anfrage in **Explore** die Datenquelle **Loki** auswählen und die ausgegebene ID in die LogQL-Abfrage einsetzen. Der Dienstfilter kann auch auf `vector-api` oder `reranker` gesetzt werden. Loki hält die Logs sieben Tage vor.

```logql
{service=~"rag-api|vector-api|reranker"} | json | request_id="frage-..."
```

Für das Versuchsprotokoll der RAG-API in Loki nach `event="http_request"` filtern. Bei validierten RAG-Aufrufen zeigt `variant` die wirksamen Einstellungen, etwa `variant.num_results` für die Treffergrenze. `outcome` unterscheidet `ok`, `no_context` und `error`. Bei einem Fehler zeigen `stage` und `problem_type` den betroffenen Schritt und den bekannten Fehlergrund.

Das Dashboard **RAG / API-Logs** zeigt die Anwendungslogs der drei APIs. Aufrufe von `/actuator` und seinen Unterpfaden sind standardmäßig ausgeblendet. Über **Actuator-Aufrufe → Anzeigen** blendest du sie ein. In Explore sind sie direkt abfragbar. Das Panel **Versuchsläufe** zeigt die Abschlusseinträge validierter RAG-Aufrufe mit Anfrage-ID, Treffergrenze bei Retrieval, Ergebnisstatus und bei Fehlern dem betroffenen Schritt und Problemtyp.

Im Dashboard **RAG / API-Endpunktstatistik** wählst du unter **Endpunkt** einen Dienst und eine Route mit HTTP-Methode aus. Die vier Kennzahlen zeigen für den eingestellten Zeitraum die Anzahl erfasster Aufrufe sowie die mittlere, minimale und maximale serverseitige Laufzeit aus Tempo. Die Übersicht darunter zeigt die Aufrufzahlen aller Endpunkte, für die im Zeitraum Messdaten vorliegen. Die Auswahl umfasst auch die Actuator-Endpunkte. Die konfigurierte Tempo-Instanz erlaubt für diese Abfragen Zeiträume von bis zu drei Stunden.

Im Dashboard **RAG / RAG-Monitoring** zeigt **HTTP-Anfragedauer je Dienst und Endpunkt (p95)** die serverseitigen Laufzeiten aller aufgerufenen Endpunkte der RAG-API, Vector-API und des Rerankers einschließlich Health und Info. Die Zeitreihen sind nach Dienst, HTTP-Methode und Routenvorlage gruppiert. Einzelne Aufrufe und ihre Dauer findest du in Grafana Explore über die Tempo-Datenquelle, etwa anhand der `X-Request-ID` als Span-Attribut `rag.request.id`.

Die Tabelle **HTTP-Aufrufversuche** führt jede Versuchs-ID einmal auf. Bei einem Timeout zeigt sie die Dauer aus Sicht der RAG-API. Die Tabelle berücksichtigt bis zu 1.000 Traces des gewählten Zeitraums mit bis zu 100 passenden Spans je Trace. Ältere Spans ohne Feld für die Messperspektive sind weiterhin in Explore sichtbar.

Ein Integrationstest kann denselben Monitoring-Pod verwenden. Dazu vor dem Testlauf `$env:RAG_TEST_MONITORING = '1'` setzen. Der Test-Pod behält seine eigene Datenbank und benutzt Tempo über `rag-monitoring`. Der Testlauf verwaltet weder den Monitoring-Pod noch dessen Volumes. Anschließend die Variable mit `Remove-Item Env:RAG_TEST_MONITORING` zurücksetzen.

#### Monitoring-Regressionstest ausführen

Der Test benötigt den laufenden Monitoring-Pod mit dem bereitgestellten Dashboard und einen Chromium-Browser. Unter Windows verwendet er standardmäßig Microsoft Edge. Über `RAG_TEST_CHROMIUM` kann der Pfad zu einem anderen Chromium-Browser gesetzt werden.

```powershell
python -m pip install -r tests/podman/requirements.txt
$credential = Get-Credential -UserName admin -Message 'Zugang zum lokalen Grafana'
$env:RAG_TEST_GRAFANA_USER = $credential.UserName
$env:RAG_TEST_GRAFANA_PASSWORD = $credential.GetNetworkCredential().Password
try {
    python -m pytest -c tests/pytest.ini tests/podman/monitoring_regression.py
} finally {
    Remove-Item Env:RAG_TEST_GRAFANA_USER, Env:RAG_TEST_GRAFANA_PASSWORD
}
```

Bei abweichender Adresse kann `RAG_TEST_GRAFANA_URL` gesetzt werden. Der explizit aufgerufene Test baut einen isolierten RAG-Testcontainer mit simulierten Upstreams. Er prüft im gerenderten Dashboard eine Zeile pro Versuchs-ID und die Timeout-Dauer aus Sicht der RAG-API. Außerdem prüft er den Trace auf eine bereinigte Fehlermeldung. Die Test-Traces unterliegen der Aufbewahrungsdauer des bestehenden Tempo. Für diesen Test sind keine produktiven RAG-Daten und kein Ollama-Modell erforderlich.

### Vector-Datenbank und API starten

Details zu Upserts, Verbindungspool und Transaktionen stehen unter [Datenbank und Ressourcenbereinigung](docs/8-3-error-handling.md#835-datenbank-und-ressourcenbereinigung).

```powershell
podman pod create --name vectorpod @ragPodNetwork -p 127.0.0.1:5432:5432 -p 127.0.0.1:5500:5500 -p 127.0.0.1:5600:5600 -p 127.0.0.1:5000:5000
podman volume create pgvector-data
podman run -d --name vectordb --pod vectorpod -e POSTGRES_USER=admin -e POSTGRES_PASSWORD=admin -e POSTGRES_DB=vector_db -e PGDATA=/var/lib/postgresql/data/pgdata -v pgvector-data:/var/lib/postgresql/data localhost/vectordb:local
# Erst fortfahren, sobald der folgende Befehl Erfolg meldet; ggf. wiederholen:
podman exec vectordb pg_isready -U admin -d vector_db
podman run -d --name vector-api --pod vectorpod --log-driver=journald -e OTEL_EXPORTER_OTLP_TRACES_ENDPOINT -e DB_HOST=127.0.0.1 -e DB_PORT=5432 -e DB_USER=admin -e DB_PASSWORD=admin -e POSTGRES_DB=vector_db localhost/vectorapi:local
```

Für den direkten Zugriff mit einem auf Windows installierten PostgreSQL-Client den veröffentlichten Port über IPv4 ansprechen. Auch Port 5432 war bei der lokalen Messung nur per IPv4 erreichbar. Der Verbindungsversuch zu `::1` wurde nach rund zwei Sekunden abgelehnt.

```powershell
psql -h 127.0.0.1 -p 5432 -U admin -d vector_db
```

### RAG-API starten

Warum Windows-`localhost` im Container nicht genügt, wozu der WSL-Gateway dient und wie die automatische Ermittlung funktioniert, erklärt die [Laufzeitsicht](docs/6-laufzeitsicht.md). Die [Ollama-Diagnose](#ollama-verbindung-prüfen) zeigt die Prüfaufrufe für beide Netzwerkwege.

Das aktuelle RAG-Image ermittelt Ollama beim ersten Modellaufruf automatisch. Im vorhandenen Vector-Pod nutzt es die lokale Vector-API:

```powershell
python scripts/build_image.py rag-api --tag rag-api:local
podman run -d --name rag-api --pod vectorpod --log-driver=journald -e OTEL_EXPORTER_OTLP_TRACES_ENDPOINT -e OLLAMA_BASE_URL -e VECTOR_API_URL=http://127.0.0.1:5500/search -e RERANKER_URL=http://127.0.0.1:5000/rerank localhost/rag-api:local
```

Für die RAG-API gelten die unabhängig konfigurierbaren Defaults `EMBEDDING_MODEL=snowflake-arctic-embed2` und `EMBEDDING_SET_ID=snowflake-arctic-embed2-v2`. Die direkten Vector-Aufrufe der CLI-Werkzeuge verwenden ohne explizite Set-ID ihren lokalen `EMBEDDING_SET_ID`-Standard. Die Importpipeline liest Modell und Set-Kennung aus ihrer Versuchskonfiguration. Die Set-Kennung wählt gespeicherte Daten und legt kein Modell fest.

Die Vector-API verwendet `embedding_set_id` in Anfragen und Antworten. Der frühere Parameter `embedding` wird ignoriert. Einzelabruf, Textsuche, Vektorsuche, Upsert und Löschen erfordern `embedding_set_id` und melden bei fehlender Angabe HTTP 400. `GET /chunks` zählt bei fehlender Set-ID alle Datensätze. RAG verwendet `embedding_set_id` und setzt ohne Angabe das konfigurierte Standard-Set ein. Zusätzliche RAG-Eingabefelder wie `filter` werden ignoriert. Die CLI wählt das Set über `--embedding-set-id`.

Gespeicherte Vektoren liefert die Vector-API ebenso wie den RAG-Fragevektor auf Anfrage als JSON-Zahlenlisten. Beim Einzelabruf `include_vector=true` in der URL setzen, etwa `GET /chunks/pg3060-1?embedding_set_id=snowflake-arctic-embed2-v2&include_vector=true`. Bei `POST /search` den booleschen Wert `include_vector: true` im JSON-Body setzen. Ohne Opt-in fehlt `vector` in diesen Antworten.

Die Ollama-Ermittlung prüft zuerst `host.containers.internal:11434`. Unter WSL werden anschließend die IPv4-Default-Gateways aus `/proc/net/route` geprüft. Nur ein erreichbarer Endpunkt mit einer Ollama-Modellliste wird übernommen und für die Prozesslaufzeit gespeichert. Bei Nichterreichbarkeit versucht der nächste Request die Ermittlung erneut. Nach einem WSL-Neustart startet der Containerprozess mit einer neuen Ermittlung. Bei einer eigenen Bridge kann deren Gateway statt des Windows-Gateways sichtbar sein; dafür oder für entfernte Modellserver lässt sich `OLLAMA_BASE_URL` beim Containerstart ausdrücklich setzen. Diese Einstellung hat Vorrang vor der Automatik. Ollama muss weiterhin aus der WSL-Umgebung erreichbar sein.

### Ollama-Verbindung prüfen

Die beiden Netzwerkwege getrennt prüfen, aus dem Projektstamm:

```powershell
# 1. Windows erreicht Ollama lokal.
Invoke-RestMethod http://localhost:11434/api/tags
# 2. Der RAG-Container ermittelt und erreicht einen Ollama-Endpunkt.
podman exec rag-api python -c "from rag.ollama_endpoint import resolve_ollama_base_url; import urllib.request; u=resolve_ollama_base_url(); print(u); print(urllib.request.urlopen(u+'/api/tags',timeout=10).status)"
```

Der zweite Befehl soll eine Basisadresse und Status `200` ausgeben. Er startet einen eigenen Prüfprozess; die laufende RAG-API speichert ihre Auswahl unabhängig davon.

| Beobachtung | Nächster Schritt |
|---|---|
| Bereits der Windows-Aufruf scheitert | Prüfen, ob die Ollama-App läuft und Port 11434 verwendet. |
| Windows funktioniert, Container scheitert | Ollama-Bindung, Zieladresse aus dem Resolver und Netzwerk-/Firewallregeln prüfen. |
| Modellliste erreichbar, E2E-Test meldet fehlende Modelle | `ollama pull snowflake-arctic-embed2` und `ollama pull phi3:mini` auf dem verwendeten Server ausführen. |
| Prüfprozess funktioniert, laufende RAG-API verwendet noch ein altes Ziel | RAG-Container neu starten; explizite Containerkonfiguration ebenfalls prüfen. |

### Datenbankschema und Wiederherstellung

[Vector/init.sql](Vector/init.sql) definiert das aktuelle Schema und wird beim ersten Start mit einem leeren Datenverzeichnis ausgeführt. Eine vorhandene Datenbank behält ihr Schema beim Containerwechsel.

Chunktext muss nach der Leertextregel von Python (`str.strip()`) mindestens ein Zeichen enthalten. Die Vector-API beantwortet reinen Whitespace mit HTTP 400. Bei einer vorhandenen Datenbank mit dem älteren Chunktext-Constraint zuerst in einer lesenden Transaktion nach Zeilen suchen, für die die neue `CHECK`-Bedingung in [der Migration](Vector/migrate_chunktext_nonblank.sql) falsch ist. Betroffene `embedding_set_id` und `chunk_id` vor der Migration prüfen. Bei einem Reimport können sich die IDs nachfolgender Chunks desselben Dokuments verschieben.

Sobald die Bestandsprüfung keine betroffenen Chunks mehr ergibt, den Constraint vom Projektstamm aus aktualisieren. PostgreSQL validiert dabei alle vorhandenen Zeilen und verwirft die Schemaänderung bei einem Verstoß.

```powershell
Get-Content -Raw Vector/migrate_chunktext_nonblank.sql | podman exec -i vectordb psql -X -v ON_ERROR_STOP=1 -U admin -d vector_db
```

Für eine vollständige Wiederherstellung ein aktuelles Backup im PostgreSQL-Custom-Format (`pg_dump -Fc`) mit `podman cp` in den Datenbankcontainer kopieren und dort `pg_restore --exit-on-error -U admin -d <leere-zieldatenbank> <dump-pfad>` ausführen. Die Zieldatenbank muss leer sein, damit der Dump Schema und Daten gemeinsam wiederherstellen kann. Das Bestandsvolume erhalten.

### Optionalen Reranker starten

```powershell
podman run -d --name reranker --pod vectorpod --log-driver=journald -e OTEL_EXPORTER_OTLP_TRACES_ENDPOINT localhost/reranker:local
Invoke-RestMethod http://127.0.0.1:5000/actuator/health -Headers @{ Accept = 'application/json' }
```

Der Reranker lädt das Defaultmodell beim Start im Hintergrund. Der Health-Endpunkt meldet bis zum erfolgreichen Laden HTTP 503. Das Image lädt `cross-encoder/ms-marco-MiniLM-L6-v2` bereits beim Build herunter. Der Standardstart reicht keine GPU durch; Hinweise für einen optionalen GPU-Start stehen unten.

Das Rerankermodell lässt sich pro Anfrage ohne erneuten Containerstart auswählen:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/rerank -Method Post -ContentType application/json -Body '{"model":"cross-encoder/ms-marco-TinyBERT-L2-v2","query":"Was ist Rom?","documents":["Rom ist eine Stadt.","Ein Fisch schwimmt."]}'
python interact.py --query "Was ist Rom?" --reranker cross-encoder/ms-marco-TinyBERT-L2-v2
```

`model` ist optional; ohne Angabe gilt das beim Start konfigurierte `RERANK_MODEL`. Ein expliziter Wert ändert diesen Default nicht. Die Antwort nennt das ausgewählte Modell als `model`; die CLI zeigt es an. Erwartet wird ein CrossEncoder mit einem skalaren Score pro Frage-Dokument-Paar. Modelle, die eigenen Remote-Code benötigen, sind nicht unterstützt. Siehe den [CrossEncoder-Vertrag](https://www.sbert.net/docs/package_reference/cross_encoder/model.html).

Der Dienst hält ein Modell aktiv. Gleiche Auswahl verwendet es erneut, ein Wechsel lädt ein anderes Modell; ein Rückwechsel lädt die Modellinstanz erneut aus dem lokalen Cache. Noch nicht vorhandene Gewichte benötigen beim ersten Aufruf einen Download. Laden und Inferenz laufen nacheinander unter einer gemeinsamen Sperre. Der Wechsel kann daher dauern und vorübergehend Speicher für beide Modelle benötigen. Ladefehler liefern HTTP 503 mit der angefragten Modellkennung, ohne auf ein anderes Modell auszuweichen; das vorher aktive Modell bleibt verfügbar. Ungültige Modellparameter liefern HTTP 400. Leere Dokumentlisten liefern eine leere Ergebnisliste mit der ausgewählten Kennung, ohne ein Modell zu laden.

Modellwechsel erfordern weder einen Image-Build noch einen Neustart. Der isolierte Integrationstest `python -m pytest -c tests/pytest.ini tests/podman/test_reranker.py --include-reranker` prüft zwei echte Modelle und den Rückwechsel; dafür muss der Download des zusätzlichen Testmodells möglich sein.

### Health-Endpunkte der APIs

Alle drei APIs bieten `GET /actuator` mit Links auf `health` und `info`. `GET /actuator/health` liefert den Status. `UP` ergibt HTTP 200. `DOWN` und `OUT_OF_SERVICE` ergeben HTTP 503. `GET /actuator/info` liefert den UTC-Buildzeitpunkt (`build.time`), sofern vorhanden, und Laufzeitinformationen wie das aktive Reranker-Modell. Die Vector-API liefert die sortierten Set-Kennungen in `embeddingSetIds`, wenn die Datenbankabfrage gelingt. Standardmäßig antworten die Endpunkte mit `application/vnd.spring-boot.actuator.v3+json`. Mit `Accept: application/json` erhält man gewöhnliches JSON. [Gemeinsame Health- und Info-Endpunkte](docs/8-3-error-handling.md#gemeinsame-health--und-info-endpunkte)

Die Images für `vector-api`, `rag-api` und `reranker` fragen `/actuator/health` alle 30 Sekunden über den eigenen Loopback-Port ab. Bei `UP` zeigt `podman ps` den Zusatz `(healthy)`. Damit bereits laufende Container den Healthcheck übernehmen, die Images neu bauen und die API-Container daraus neu erstellen. [Images bauen](#images-bauen)

### Einzelne Dienste und Details

Die [Vector-Kurzanleitung](Vector/README.txt) beschreibt den direkten Datenbankzugriff. Die [Bausteinsicht](docs/5-0-bausteinsicht.md), [Laufzeitsicht](docs/6-laufzeitsicht.md), [Verteilungssicht](docs/7-verteilungssicht.md) und das [Testkonzept](docs/8-1-testkonzept.md) beschreiben den Podman-Betrieb. Die Verteilungssicht zeigt Windows-/WSL-Grenzen, Pods, Container, Ports und persistente Speicher sowie die Unterschiede zwischen Neuaufbau, bestehendem Betrieb und Teststack.

### Automatisierte Tests: Unit und Podman-Integration

Den Importmodus und die Suchpfade für Testmodule beschreibt die [pytest-Konfiguration im Testkonzept](docs/8-1-testkonzept.md#pytest-konfiguration-und-temporäre-dateien).

Die Testarten sind getrennt: containerfreie Unit-Tests liegen in `tests/unit`; Podman- und externe Dienst-Integrationstests liegen in `tests/podman`. `tests/conftest.py` stellt gemeinsame pytest-Optionen bereit. `tests/podman/conftest.py` baut den isolierten Containerstack auf und räumt ihn anschließend ab.
Die pytest-Konfiguration deaktiviert den Cache-Provider (`-p no:cacheprovider`), damit kein Zugriff auf `.pytest_cache` erforderlich ist. Die Chunking-Tests legen eindeutige UTF-8-Testdateien direkt in `tests/unit` an und löschen sie selbst. Diese Chunking-Tests benötigen keine temporären Verzeichnisse. Pytest-Tempverzeichnisse (`tmp_path`/`tmpdir`) liegen durch `tests/conftest.py` immer außerhalb des Checkouts in einem eindeutigen Unterverzeichnis des System-/Benutzer-Tempbereichs. Ein explizites `--basetemp` innerhalb des Projekts wird vor Testbeginn zurückgewiesen; auch ein Tempbereich aus Umgebungsvariablen darf nicht im Projekt liegen. `PYTEST_DEBUG_TEMPROOT` kann die Fixture-Verzeichnisse nicht ins Projekt umleiten. Private Windows-ACLs solcher Verzeichnisse bleiben damit außerhalb des Projekts.

Auch bei pytest-Aufrufen aus tests, tests/unit und tests/podman greift die gemeinsame Temp-/Cache-Absicherung. Ein ausdrücklich aktivierter Cache-Provider wird vor seiner Initialisierung in den externen Tempbereich (rag-pytest-cache) umgeleitet, selbst bei überschriebenem addopts/cache_dir. Grenzen (insbesondere --noconftest/--confcutdir) siehe [Testkonzept](docs/8-1-testkonzept.md); historische Prüfnachweise stehen im [Changelog](changelog.md).

Voraussetzungen für Unit-Tests sind Python und die Testabhängigkeiten. Podman-Integration benötigt zusätzlich eine gestartete Podman-Machine. Ollama-Tests setzen eine Host-Instanz auf `localhost:11434` und das Modell `snowflake-arctic-embed2` voraus.
Bei Exitcode 125 zuerst `podman info` aus derselben Ausfuehrungsumgebung pruefen. Meldet Podman beim Lesen seiner SSH-Identitaet unter `%USERPROFILE%\.local\share\containers\podman\machine` einen Zugriffsfehler, benoetigt der Testprozess Zugriff auf diese Datei. In einer eingeschraenkten Agent-Sandbox die isolierten Tests mit genehmigtem Zugriff ausserhalb der Sandbox ausfuehren; Schluessel und Dateirechte unveraendert lassen.


```powershell
python -m pip install -r tests/podman/requirements.txt
# Nur Unit-Tests
python -m pytest -c tests/pytest.ini tests/unit
# Standard-Integration: PostgreSQL/pgvector und Vector-API
python -m pytest -c tests/pytest.ini tests/podman
```

Optionale Integrationstests und gemeinsamer Lauf:

```powershell
python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker
python -m pytest -c tests/pytest.ini tests/podman --include-ollama
# Ende zu Ende: Testkorpus importieren und Frage mit echten Modellen beantworten
python -m pytest -c tests/pytest.ini tests/podman/test_rag_e2e.py --include-rag --include-ollama
# Unit-Tests plus alle Integrationstests
python -m pytest -c tests/pytest.ini tests --all
# Ohne Podman; optionale Ollama-Tests bleiben ohne --include-ollama deaktiviert
python -m pytest -c tests/pytest.ini tests --no-podman
# Test-Pod und Volume zur Fehlersuche behalten
python -m pytest -c tests/pytest.ini tests --all --keep-podman
```

`--all` aktiviert die optionalen RAG-, Reranker- und Ollama-Gruppen. Der Reranker lädt sein Modell beim Image-Build. Alle Podman-Ressourcen und Testdaten sind von regulären Stack-Ressourcen getrennt.
Für den Ende-zu-Ende-Test auf dem Host vorab `ollama pull snowflake-arctic-embed2`, `ollama pull phi3:mini` und `ollama pull gemma3:4b` ausführen. Der Import verwendet `gemma3:4b` für Keywords. Embedding- und Antwortmodell müssen auch aus dem RAG-Container über den automatisch ermittelten oder explizit konfigurierten Endpunkt erreichbar sein. Podman weist dem Teststack dynamische Loopback-Ports zu. Ein regulärer Stack kann parallel weiterlaufen. PostgreSQL wird nur innerhalb des Test-Pods angesprochen. Die RAG-API verwendet dort `VECTOR_API_URL=http://127.0.0.1:5500/search` für die eigene Vector-API. Außerhalb der Tests bleibt der Standard `http://host.containers.internal:5500/search` erhalten; `VECTOR_API_URL` kann ihn beim Containerstart überschreiben.

Bei Verbindungsfehlern Windows-Aufruf und Container-Aufruf getrennt prüfen; ein erfolgreicher Host-Test beweist keinen Zugriff aus dem Container. Siehe [Ollama-Diagnose](#ollama-verbindung-prüfen) und [Einrichtung der Hintergrund-App](#externen-modelldienst-ollama-auf-windows-vorbereiten). `OLLAMA_HOST_URL` setzt die Adresse für den E2E-Import (Standard `http://localhost:11434`); `OLLAMA_CONTAINER_URL` setzt optional die Adresse aus dem Testcontainer (ohne Vorgabe: automatische Ermittlung). Beide müssen denselben Modellserver erreichen. Die Testfixture reicht die Containeradresse als `OLLAMA_BASE_URL` weiter.

Tests nutzen dieselbe automatische Ermittlung wie die reguläre RAG-API. Eine zuvor manuell gesetzte Testadresse bei Bedarf entfernen:

```powershell
Remove-Item Env:OLLAMA_CONTAINER_URL -ErrorAction SilentlyContinue
python -m pytest -c tests/pytest.ini tests/podman/test_rag_e2e.py --include-rag --include-ollama
```

`OLLAMA_CONTAINER_URL` bleibt als ausdrückliche Testkonfiguration verfügbar und wird als `OLLAMA_BASE_URL` an den Testcontainer weitergereicht. Ohne diese Variable prüft die Vorabprüfung denselben Resolver wie die RAG-API. Ein erfolgreicher Host-Test gegen `localhost` prüft den Netzwerkweg aus dem Container nicht.

Der Test prüft vor dem Import die Modellverfügbarkeit über `/api/tags`. Danach importiert er `tests/podman/fixtures/early_rome.txt` über `Ingest.pipeline` mit Keyword-Anreicherung und normalisierten Embeddings. Die Pipeline schreibt über die Vector-API des Test-Pods in ein eigenes Embedding-Set. Anschließend fragt der Test „Wer beherrschte in der Frühzeit Roms das westliche Mittelmeer“ über die RAG-API ab und prüft den Karthago-Quellabschnitt, den Antwortinhalt und Generierungsmetriken.

### NVIDIA-GPU unter Windows mit WSL2 und Podman

Der Standardstart benötigt keine GPU. Für einen optionalen NVIDIA-GPU-Start unter WSL2 werden ein passender Windows-NVIDIA-Treiber, `/dev/dxg` und die WSL-Treiberbibliotheken benötigt. Bei einem Neuaufbau kann der Reranker statt des CPU-Starts so gestartet werden:

```powershell
podman run -d --name reranker --pod vectorpod --log-driver=journald --device /dev/dxg -v /usr/lib/wsl/lib:/usr/lib/wsl/lib:ro -v /usr/lib/wsl/drivers:/usr/lib/wsl/drivers:ro -e LD_LIBRARY_PATH=/usr/lib/wsl/lib localhost/reranker:local
```

Die Geräteweitergabe allein garantiert keine CUDA-Inferenz; auch die installierte torch-Variante muss CUDA unterstützen. Diese optionale Konfiguration ist kein Bestandteil der Standard-Testfixture. Die zusätzliche Einbindung von `/usr/lib/wsl/drivers` ist erforderlich: Fehlen diese Treiberdateien, kann CUDA trotz sichtbarem `/dev/dxg` mit `cuInit: 100` scheitern.

Voraussetzungen und Prüfung:

1. Aktuellen NVIDIA-Windows-Treiber mit WSL-CUDA-Unterstützung installieren.
2. WSL2 verwenden und die Podman-Machine starten (`podman machine start`).
3. In der Podman-Machine prüfen, dass `/dev/dxg` und `/usr/lib/wsl/lib/libcuda.so.1` vorhanden sind.
4. Nach dem Start des Rerankers GPU-Erkennung prüfen:

```powershell
podman exec reranker python -c "import torch; print('CUDA verfügbar:', torch.cuda.is_available()); print('Geräte:', torch.cuda.device_count()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'keine')"
```

Bei erfolgreicher GPU-Einrichtung liefert die Prüfung `CUDA verfügbar: True` und den Namen der NVIDIA-Grafikkarte. Andernfalls Treiberbereitstellung und CUDA-Unterstützung der installierten torch-Variante prüfen; die Inferenz kann weiterhin auf CPU laufen.

### Vector-API nach Pod-Neustart

`podman pod start vectorpod` startet die Container, wartet aber nicht auf die Datenbankbereitschaft. Sobald PostgreSQL bereit ist, erholt sich die Vector-API ohne Containerneustart. Bei einem Datenbankausfall liefern gültige Anfragen an die Datenendpunkte HTTP 503 mit `dependency-unavailable`. Ungültige Requests werden vorher mit HTTP 400 zurückgewiesen. `/actuator/info` liefert die lokalen Informationen auch bei fehlendem Datenbankzugriff. [Zeitlimits und Initialisierungsversuche](docs/8-3-error-handling.md#834-timeouts-und-wiederholungen)

Für die Übernahme von Codeänderungen im laufenden Stack gilt der Ablauf unter [Laufende API-Images aktualisieren](#laufende-api-images-aktualisieren). Ein Containerneustart verwendet weiterhin das Image, aus dem der Container erstellt wurde.

Der Import-Integrationstest verwendet die Importpipeline mit echter Keyword-Anreicherung und echten Embeddings. Er verwendet die Vector-API im isolierten Test-Pod, einen eindeutigen Variantenfilter und entfernt seine Chunks auch bei Fehlern. Voraussetzung: Host-Ollama (`OLLAMA_HOST_URL`, Standard `http://localhost:11434`) mit `gemma3:4b` und `snowflake-arctic-embed2`; kein RAG-Container erforderlich. Modelle vorher mit `ollama pull gemma3:4b` und `ollama pull snowflake-arctic-embed2` bereitstellen.

```powershell
python -m pytest -c tests/pytest.ini tests/podman/test_import_pipeline_integration.py --include-ollama
```

## RAG-Antworten und Metriken

`/process` liefert bei leerem Retrievalkontext HTTP 200 mit status no_context, chunks [] und metrics null; es wird kein Antwortmodell aufgerufen. Fehlerhafte Retrievalantworten liefern HTTP 502 Problem Details. Bei normalen Antworten sind fehlende/ungültige Einzelmetriken null; answer_rate ist bei fehlender oder nullwertiger eval_duration null. Clients müssen null-Werte unterstützen. Nach Codeänderungen Images neu bauen und Container neu erstellen.

## CLI verwenden: Fehlerbehandlung und Validierung

Bei technischen Fehlern zeigt `interact.py` den von der RAG-API gemeldeten Verarbeitungsschritt in verständlicher Form an, etwa „Quellensuche fehlgeschlagen“ oder „Antworterstellung fehlgeschlagen“. Eine erfolgreich verarbeitete Frage mit fehlendem Quellenbeleg erscheint im normalen Antwortbereich.

Für `interact.py` und `analyze.py` konfiguriert `RAG_API_BASE_URL` die RAG-Basisadresse. Der Standard ist `http://127.0.0.1:5600`. Gib die Adresse ohne Endpunktpfad an. Bei `--query` ergänzt `interact.py` den Pfad `/process`. Die RAG-API orchestriert Ollama, Vector-API und Reranker. Die CLI prüft die Argumente, zeigt die Ergebnisse an und exportiert sie nach `search_results.json`. Exitcode 0 steht für Erfolg einschließlich `no_context`, 1 für Verarbeitungs- oder Exportfehler und 2 für Argumentfehler.

`interact.py` sendet standardmäßig `metric=cosine`, `num_results=5` und `top_k=6`. `--top_k 0` deaktiviert Reranking. `--embedding-set-id`, `--answer-model` und `--reranker` überschreiben die Standards des RAG-Dienstes. Der Export enthält die ursprünglichen nichtleeren Retrievalpassagen. Ein neuer Export ersetzt `search_results.json` erst nach vollständigem Schreiben. Die Ausgabe zeigt ausgewählte Chunks in Kontextreihenfolge. Bei `no_context` erfolgt kein Export.

`POST /process` akzeptiert neben query, embedding_set_id, metric und num_results die optionalen Felder `top_k` (Integer >= 0, Standard 0), `reranker` und `answer_model` (nichtleere Strings). Ohne Angabe bleiben API-Defaults metric=euclidean und Antwortmodell gemma4:e4b erhalten. Die Antwort behaelt response, metrics und chunks und ergaenzt `status` (ok/no_context), `retrieved_results` und `selected_results` (jeweils chunk_id und chunktext) sowie `reranking` (null oder model und duration in Sekunden). chunks nennt ausgewaehlte IDs. `answer_model` enthält die Kennung des Modells, mit dem die Antwort erzeugt wurde. `interact.py` zeigt diese Kennung an. Bei `no_context` sind `metrics` und `answer_model` jeweils `null` und die Modellzeile entfällt.

Die RAG-API erreicht den Reranker im gemeinsamen Pod über `RERANKER_URL=http://127.0.0.1:5000/rerank`. Das Standardmodell des Rerankers lässt sich über `RERANK_MODEL` konfigurieren.

Bei einem endgültigen Timeout eines HTTP-Provideraufrufs liefert die RAG-API HTTP 504 mit `dependency-timeout`. Ein endgültiger Verbindungsfehler ergibt HTTP 503 mit `dependency-unavailable`. Fehlende oder nicht ladbare Modelle, die der Provider als Modellfehler meldet, ergeben HTTP 503 mit `model-unavailable`. Die RAG-API gibt die Request-ID als `X-Request-ID` an aufgerufene Dienste weiter. Die Zeitlimits und Wiederholungsregeln stehen im [Fehlerkonzept](docs/8-3-error-handling.md#834-timeouts-und-wiederholungen).

CLI-Validierung: --metric erlaubt ausschließlich cosine und euclidean (euklidische/L2-Distanz). L2 ist kein akzeptierter Parameterwert. Ungültige Optionen werden einzeln mit Parametername und erlaubten Werten beziehungsweise Grenzen gemeldet; Exitcode 2, ohne Dienstaufruf.

CLI-Validierungsfehler werden auf Deutsch ausgegeben, einschließlich fehlender Pflichtparameter/Werte, unbekannter Optionen und ungültiger Ganzzahlen. Beispiel: Parameter --metric: 'L2' ist ungültig; erlaubt sind cosine und euclidean (L2-Distanz). Parameterabkürzungen sind deaktiviert, damit Tippfehler nicht unbemerkt als andere Option interpretiert werden. Exitcode bleibt 2.

Das Antwortmodell lässt sich pro Aufruf mit `python interact.py --query "Was ist Rom?" --answer-model phi3:mini` wählen. Ohne Option verwendet der RAG-Dienst sein `ANSWER_MODEL` mit dem Standard `gemma4:e4b`. Bei einem direkten `POST /process` lässt sich das Modell im JSON-Feld `answer_model` setzen. Das Modell muss in Ollama installiert sein. Für den Standard verwende `ollama pull gemma4:e4b`.

Die CLI-Ausgabe gliedert sich durch Leerzeilen in Retrieval (Treffer und Export), Reranking (Modell, Laufzeit und ausgewaehlte Chunks) und Antwortgenerierung (Antwort, Laufzeiten und Tokenmetriken). Laufzeiten erscheinen einheitlich in Sekunden mit zwei Nachkommastellen; fehlende Werte als nicht verfuegbar. Deaktiviertes oder mangels Kontext ausgelassenes Reranking wird entsprechend angezeigt.

```powershell
python interact.py --find "westliches Mittelmeer" --embedding-set-id snowflake-arctic-embed-v2
```

`--find` und `--query` schließen sich aus. `--find` sucht direkt über die Vector-API im gewählten Embedding-Set nach dem wörtlichen Teilstring und ignoriert die Groß- und Kleinschreibung. Die CLI gibt `chunk_id` und `chunktext` für bis zu zehn Treffer in der gelieferten Reihenfolge aus. Die Vector-API garantiert dabei keine Sortierung. Die Basisadresse für diesen Modus ist standardmäßig `http://127.0.0.1:5500` und lässt sich über `VECTOR_API_BASE_URL` setzen.

Unter `timings` liefert `POST /process` die serverseitigen Zeiten `retrieval_duration`, `reranking_duration`, `generation_duration` und `pipeline_duration` in Sekunden. Das Frage-Embedding ist in `retrieval_duration` enthalten und zusätzlich als `embedding_duration` verfügbar. Bei übersprungenem Reranking ist `reranking_duration` null. Bei `no_context` umfasst die Generierungsdauer die Kontextprüfung und das Erstellen der Hinweismeldung.

Die Einzelendpunkte verwenden dieselben Messgrenzen. Die Messung beginnt nach der Eingabevalidierung mit der fachlichen Verarbeitung und endet mit dem vollständigen Ergebnis im RAG-Dienst. Die Pipelinezeit umfasst die gesamte fachliche Verarbeitung. Optionale Evaluationsdiagnostik, Antwortserialisierung, Übertragung zum Client und lokaler Export liegen außerhalb der Messung. `interact` zeigt die Dienstzeiten in Sekunden mit zwei Nachkommastellen an. Fehlerantworten enthalten keine Teillaufzeiten.

## Einzelne RAG-Schritte evaluieren

An den Evaluationsendpunkten kann `analyze.py` Distanzdiagnostik abrufen und aus den Treffern eine Antwort erzeugen. Es ruft `/evaluate/retrieve` auf und erstellt aus der Frage, den gefundenen Treffern und der optionalen Modellwahl die Anfrage an `/evaluate/generate`. Standardmäßig sendet es `metric=cosine` und `num_results=5`. `--embedding-set-id` und `--answer-model` überschreiben die Standards des RAG-Dienstes. `--compare-gold` aktiviert den Vergleich mit dem im Skript hinterlegten vollständigen Gold-Chunk.

```powershell
python analyze.py --query "Was ist Rom?" --metric cosine --compare-gold
```

Mit `--compare-gold CHUNK_ID` lädt `analyze.py` den gespeicherten `chunktext` aus der Vector-API und verwendet ihn als Referenztext. Chunk-Abruf und Retrieval verwenden dasselbe Embedding-Set. Ohne `--embedding-set-id` verwendet dieser Modus den lokalen Standard (`EMBEDDING_SET_ID`, sonst `snowflake-arctic-embed2-v2`). `VECTOR_API_BASE_URL` konfiguriert die Vector-API und hat den Standardwert `http://127.0.0.1:5500`. Fehlt der Chunk im gewählten Set, endet die Analyse mit einer Fehlermeldung.

Die RAG-API bietet drei POST-Endpunkte für getrennte Evaluationsschritte. Sie nutzen dieselbe fachliche Verarbeitung wie `/process` und führen jeweils einen Schritt aus. Das Analysewerkzeug kann Treffer mit dem hinterlegten Gold-Chunk vergleichen. Eine automatisierte Bewertung der generierten Antworten ist nicht Teil dieser Endpunkte.

| Endpunkt | Eingabe | Ausgabe und Weiterverwendung |
|---|---|---|
| `/evaluate/retrieve` | query, optional embedding_set_id, metric (Standard euclidean), num_results (5), vector, include_distances, include_query_vector, reference_text | Treffer mit Rankingdistanz, optionaler Fragevektor, Modell/Set/Metrik, Laufzeiten, Trefferzahl und optionale Diagnostik. |
| `/evaluate/rerank` | query, results (Liste von Chunkobjekten), optional reranker und top_k (5) | results in neuer Reihenfolge, erhaltene Trefferfelder sowie rerank_score und original_index; Modell, ausgewaehlte Anzahl und Laufzeit. |
| `/evaluate/generate` | query, results, optional answer_model, system_prompt, user_prompt | Antwort, verwendete Chunk-IDs in `chunks`, Modellkennung in `answer_model`, Status, Ollama-Metriken und serverseitige Laufzeit. |

`results` enthalten mindestens `chunk_id` und `chunktext`. Jeder Endpunkt validiert die eigenen Eingabefelder vor dem ersten Dienstaufruf und ignoriert zusätzliche Felder auf oberster Ebene. Der Aufrufer erstellt jede Folgeanfrage aus seiner ursprünglichen Frage, den ausgewählten Treffern und den Optionen für diesen Schritt. `query` gehört zur Eingabe aller drei Schritte, `top_k` zur Eingabe von Rerank. Die Antworten enthalten diese Felder nicht. Zum Überspringen von Reranking kann der Aufrufer die Retrieve-Treffer direkt für die Generate-Anfrage verwenden. Jeder Schritt kann ebenso mit einer gespeicherten oder von Hand erstellten Eingabe aufgerufen werden. Es gibt keinen serverseitigen Sitzungszustand und keine impliziten Folgeaufrufe.

Für eine Wiederholung der Generierung speichert der Aufrufer seinen Anfrage-Body. Wenn er das Modell ursprünglich dem Serverstandard überlassen hat, kann er die ausgegebene Modellkennung als `answer_model` in die neue Anfrage übernehmen.

Beispiel in PowerShell:

```powershell
$base = 'http://127.0.0.1:5600'
$query = 'Wer beherrschte das westliche Mittelmeer?'
$retrieved = Invoke-RestMethod "$base/evaluate/retrieve" -Method Post -ContentType 'application/json' -Body (@{
    query = $query
    embedding_set_id = 'snowflake-arctic-embed2-v2'
    num_results = 5
} | ConvertTo-Json)
# Objekte fuer spaetere Versuchsreihen speichern, statt Retrieval zu wiederholen.
$retrieved | ConvertTo-Json -Depth 30 | Set-Content retrieved.json -Encoding utf8
$ranked = Invoke-RestMethod "$base/evaluate/rerank" -Method Post -ContentType 'application/json' -Body (@{
    query = $query
    results = $retrieved.results
    top_k = 2
} | ConvertTo-Json -Depth 30)
$answer = Invoke-RestMethod "$base/evaluate/generate" -Method Post -ContentType 'application/json' -Body (@{
    query = $query
    results = $ranked.results
    answer_model = 'gemma4:e4b'
} | ConvertTo-Json -Depth 30)
$answer.response
$answer.metrics
```

Optionaler Retrieve-Vektor ist eine JSON-Zahlenliste mit 1024 Komponenten, die in `float32` endlich darstellbar sind. Für Cosinus muss nach der Konvertierung mindestens eine Komponente ungleich null sein. Ein bereitgestellter Vektor wird ohne erneute Normalisierung verwendet. Die Embedding-Erzeugung entfällt dann, `embedding_model` und `embedding_duration` sind null. Die Trefferzahl steht unter `metrics.retrieved_count`.

`include_query_vector: true` gibt den verwendeten Fragevektor als JSON-Zahlenliste im Feld `vector` aus. Das ist unabhängig von `include_distances`. Die Trefferobjekte enthalten keine Vektoren.

`include_distances: true` liefert `diagnostics.hits` in der Reihenfolge der Suchtreffer. Jeder Eintrag enthält `chunk_id`, die Rankingdistanz `distance`, `cosine_similarity` und `euclidean_distance`. Die Cosinus-Ähnlichkeit für einen Nullvektor ist `null`. Ein nichtleerer `reference_text` liefert beide Vergleichswerte in `diagnostics.reference`. Der Dienst erzeugt dabei Frage- und Referenzembedding mit demselben Modell. Die Kombination von `reference_text` mit einem vom Client gelieferten `vector` ergibt HTTP 400.

`/evaluate/retrieve` entfernt leere Treffertexte innerhalb der Retrievalzeit. `results` und die optionale Distanzdiagnostik beziehen sich auf die verbleibenden Treffer. Die Treffer in `results` enthalten `embedding_set_id`, `chunk_id`, `chunktext` und `distance`. Eine unpassende Set-ID oder ungültige Rankingdistanz in einem verbleibenden Treffer führt zu HTTP 502.

`/evaluate/rerank` validiert die Trefferstruktur und reicht die Texte in Eingabereihenfolge unverändert an den konfigurierten Reranker weiter. `original_index` bezieht sich auf diese Eingabeliste. Damit lassen sich eigene Filterregeln testen. Der mitgelieferte Reranker bewertet bei aktivem Reranking auch leere oder ausschließlich aus Whitespace bestehende Dokumenttexte unverändert. Bei `top_k: 0` gibt die RAG-API alle übergebenen Treffer direkt zurück. Eine leere Trefferliste ergibt `no_context` ohne Provideraufruf. `/evaluate/generate` entfernt leere Texte bei der Kontextbildung und liefert bei leerem Kontext `no_context` und `metrics: null`.

Die Evaluationsendpunkte liefern unter `timings` jeweils `retrieval_duration` mit `embedding_duration`, `reranking_duration` oder `generation_duration`. Unter `metrics` stehen die verfügbaren Tokenzahlen und bei der Generierung die Antwortrate.

Für Fragevektoren benötigt die RAG-API Ollamas `POST /api/embed`. Sie sendet `truncate: false`, damit überlange Fragen abgelehnt werden. Ollamas `prompt_eval_count` erscheint als `metrics.embedding.prompt_tokens`.

Eigene `user_prompt`-Vorlagen erlauben ausschließlich `{context}` und `{question}` als Platzhalter. Literale Klammern müssen verdoppelt werden. `/process` verwendet die Standardprompts und ignoriert `system_prompt` und `user_prompt`. Generate verwendet ohne eigene Vorlagen dieselben Standardprompts.

Die Importpipeline bildet Chunk-IDs aus dem Dateistamm und der Chunknummer ab 1. Aus `rom.band1.txt` entsteht `rom.band1-1`, aus `rom` entsteht `rom-1`. Der Stamm muss innerhalb eines Embedding-Sets eindeutig sein; etwa `rom.txt` und `rom.md` kollidieren weiterhin (akzeptiertes Risiko R-02). Gegenueber alten Imports mehrteiliger Dateinamen entstehen andere IDs. Vor deren Wiederholungsimport den Altbestand pruefen und Bereinigung planen; alte Schluessel werden nicht automatisch entfernt oder migriert.

## Referenzdatensatz mit evaluate auswerten

Das Beispiel zeigt die vorgesehene Bedienung der [evaluate-CLI](docs/5-3-6-evaluate.md#536-evaluate). `prepare-gold` erzeugt die Gold-Chunk-Zuordnung als lokale Datei. `run` berechnet die Kennzahlen und veröffentlicht den vollständig bewerteten Lauf beim eingerichteten [MLflow-Dienst](docs/7-verteilungssicht.md#77-mlflow-tracking).

Nach Abschluss des Imports bereitet der Experimentator zwei Fragenlisten für `rom-chunks-1000` vor. Er speichert die [JSON-Beispielkonfiguration](docs/5-3-6-evaluate.md#json-versuchskonfiguration) als `evaluation/configs/rom-mit-reranking.json` und eine Kopie als `evaluation/configs/rom-ohne-reranking.json`. In der Kopie setzt er `name` auf `rom-ohne-reranking` und `reranking.enabled` auf `false`. MLflow zeigt den jeweiligen Konfigurationsnamen als `experiment_config_name`. Beide Läufe verwenden dieselbe Gold-Chunk-Datei, `num_results = 20`, `top_k = 5`, dieselben Modellkennungen und dieselben Generierungsprompts.

```powershell
python -m evaluate prepare-gold `
  --reference references/kapitel-01.json `
  --reference references/kapitel-02.json `
  --embedding-set-id rom-chunks-1000 `
  --document-version mommsen-2026-12-22-a `
  --output artifacts/evaluation/rom-chunks-1000-a.gold.json

$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5001'
$gold = 'artifacts/evaluation/rom-chunks-1000-a.gold.json'

python -m evaluate run `
  --gold $gold `
  --config evaluation/configs/rom-ohne-reranking.json `
  --experiment rom-retrieval `
  --run-name ohne-reranking

python -m evaluate run `
  --gold $gold `
  --config evaluation/configs/rom-mit-reranking.json `
  --experiment rom-retrieval `
  --run-name mit-reranking
```

Ohne Reranking bewertet `evaluate` die ersten fünf Retrieval-Treffer. Mit Reranking bewertet die CLI die sortierte Reranking-Ausgabe bis zur selben Grenze. Für den Vergleich grenzt der Experimentator das Experiment in MLflow unter **Model training** auf `FINISHED` ein, wählt beide Läufe aus und öffnet **Compare**. MLflow zeigt das von der CLI veröffentlichte MRR, Recall@5 und die wirksame Konfiguration.

Bei unterschiedlichen `top_k` erscheinen die Recall-Ergebnisse unter eigenen Schlüsseln wie `recall_at_5` und `recall_at_15`. Unter **Metrics** stehen Messwerte einschließlich `0`. Bei fehlender Bewertbarkeit steht unter **Parameters** der zugehörige Status „nicht bewertbar“. Fehlen beide Einträge, wurde die Kennzahl in diesem abgeschlossenen Lauf nicht erhoben. [MLflow-Datenvertrag](docs/5-3-7-mlflow.md#mlflow-datenvertrag)

## Dokumentimport

Aufrufe, Versuchskonfigurationen und Zwischenartefakte beschreibt die [Anleitung zum Dokumentimport](Ingest/README.md).

Den Importabschluss und die Wiederaufnahme beschreibt die [Importanleitung](Ingest/README.md#abbruch-wiederaufnahme-und-teilimport).

## Referenzbewertung und Versuchsvergleich

Installiere die CLI-Abhängigkeiten mit `python -m pip install -r evaluate/requirements.txt`.
Starte Vector-API und RAG-API und stelle in Ollama das Modell `gemma4:e4b`
sowie ein ausreichend großes Kontextfenster bereit. Verwende ein vollständig
importiertes Embedding-Set.

Starte MLflow einmalig als eigenen Container. Das Volume enthält SQLite und
die vom Server bereitgestellten Artefakte.

```powershell
podman volume create mlflow-data
podman run -d --name mlflow -p 127.0.0.1:5001:5000 -v mlflow-data:/var/lib/mlflow `
  ghcr.io/mlflow/mlflow:v3.19.0 mlflow server --host 0.0.0.0 --port 5000 `
  --backend-store-uri sqlite:////var/lib/mlflow/mlflow.db `
  --serve-artifacts --artifacts-destination /var/lib/mlflow/artifacts
```

Speichere die Versuchseinstellungen im [JSON-Format für evaluate](docs/5-3-6-evaluate.md#json-versuchskonfiguration)
und führe die beiden Schritte aus.

```powershell
python -m evaluate prepare-gold --references referenzen.json --embedding-set-id rom-chunks-1000 --document-version mommsen-v1 --output mommsen-v1.gold.json
python -m evaluate run --gold mommsen-v1.gold.json --config versuch.json
```

Unter **Parameters** findest du in neuen Läufen den projekt-relativen Pfad zur Gold-Datei unter `gold_artifact_path` und den ursprünglichen Dateinamen der Konfiguration unter `experiment_config_filename`.
Bewahre das Gold-Artefakt unter seinem eindeutigen Dateinamen auf. Nach einer
Änderung der Referenzen oder des Chunkbestands bereite eine neue Datei vor.
Unter <http://127.0.0.1:5001> in der Ansicht **Model training** öffnest du das Experiment `rag-evaluation`,
filterst nach `FINISHED` und wählst die gewünschten Läufe für **Compare** aus.
Messwerte stehen unter **Metrics**. Unter **Parameters** stehen die
Bewertungsgrundlagen und die Statuswerte für nicht bewertbare Metriken.
Fehlen Messwert und Metrikstatus, wurde die Kennzahl nicht erhoben.

Für die isolierte Laufzeitabnahme von Evaluation und Tracking installiere
zusätzlich Playwright (`python -m pip install playwright`). Der Browsertest
verwendet das lokal installierte Microsoft Edge. Die Modellfälle benötigen
`snowflake-arctic-embed2`, `phi3:mini` und `gemma4:e4b` in Ollama.

```powershell
python -m pytest -c tests/pytest.ini tests/podman/test_evaluate_tracking.py --include-rag --include-reranker --include-ollama
```

Der Test startet ein eigenes MLflow-Volume und nutzt dynamische Loopback-Ports.
`EVAL_MLFLOW_IMAGE` kann das standardmäßig verwendete Image `ghcr.io/mlflow/mlflow:v3.19.0`
für den Test überschreiben.
