<!--

purpose: "Zuordnung ausführbarer Bausteine zu Infrastruktur, Umgebungen und Betriebsvarianten."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Relevante Betriebs- und Testumgebungen separat darstellen. Bausteine aus Kapitel 5 den Hosts, Pods oder Containern zuordnen und relevante Netzwerkgrenzen, Verbindungen und persistente Speicher benennen."
  - "Hier die Topologie und ihre Bedeutung dokumentieren. Laufzeitabläufe gehören in Kapitel 6, konkrete Setup- und Startbefehle in die README."
  - "Die Soll-Topologie für Betrieb und Tests beschreiben. Platzierung, Netzgrenzen und Lebensdauer der Ressourcen festlegen. Umsetzungsberichte und offene Arbeitspakete gehören nicht in diese Sicht."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# 7 Verteilungssicht – Römer-RAG

Diese Sicht legt die Soll-Topologie für den lokalen Windows-/WSL-Einzelplatzbetrieb mit fachlichem Pod und Monitoring-Pod sowie für die isolierte Testumgebung fest. Zuständigkeiten, Laufzeitabläufe und Einrichtung beschreiben die [Bausteinsicht](5-0-bausteinsicht.md), die [Laufzeitsicht](6-laufzeitsicht.md) und die [Projekt-README](../README.md).

## 7.1 Infrastruktur und gemeinsamer Pod

Die Wahl des gemeinsamen Pods ist in [Entscheidung 9.9](9-architekturentscheidungen.md#99-gemeinsamer-pod-für-den-lokalen-betrieb) dokumentiert.

```mermaid
flowchart TB
    subgraph windows["Windows-Host"]
        cli["PowerShell / Podman-Client / Python-Import / pytest"]
        browser["Browser"]
        ollama["Ollama-Hintergrund-App · 11434"]
        models[("Ollama-Modelle im Windows-Benutzerprofil")]
        subgraph project["Projekt-Arbeitsverzeichnis"]
            tempoconfig["Tempo-Konfiguration"]
            grafanaconfig["Grafana-Provisionierungsdateien und Dashboard-Definitionen"]
        end
        subgraph wsl["WSL2 · Podman-Machine"]
            engine["Podman-Engine und Image-Speicher"]
            subgraph pod["Pod vectorpod · gemeinsame Netzwerkumgebung"]
                infra["Infrastrukturcontainer · Portzuordnungen"]
                db["vectordb · PostgreSQL/pgvector · 5432"]
                vector["vector-api · 5500"]
                rag["rag-api · 5600"]
                rerank["Optional: reranker · 5000"]
                rag -->|"127.0.0.1:5000"| rerank
                rag -->|"127.0.0.1:5500"| vector
                vector -->|"127.0.0.1:5432"| db
            end
            subgraph monitoring["Monitoring-Pod"]
                moninfra["Infrastrukturcontainer · Portzuordnung"]
                grafana["Grafana"]
                tempo["Tempo"]
                alloy["Alloy"]
                loki["Loki"]
                moninfra --> grafana
                grafana -->|"Tempo-Abfrage · Loopback"| tempo
                grafana -->|"Loki-Abfrage · Loopback"| loki
                alloy -->|"Log-Push · Loopback"| loki
            end
            journal["Podman-Journal"]
            rag -. JSON-Logs .-> journal
            vector -. JSON-Logs .-> journal
            rerank -. JSON-Logs .-> journal
            journal -->|"schreibgeschützt"| alloy
            rag -->|"OTLP/HTTP"| tempo
            vector -->|"OTLP/HTTP"| tempo
            rerank -->|"OTLP/HTTP"| tempo
            mlflow["mlflow · Tracking-API und Weboberfläche"]
            mlflowvolume[("Named Volume mlflow-data")]
            mlflow ---|"/var/lib/mlflow"| mlflowvolume
            volume[("Named Volume pgvector-data")]
            tempovolume[("Named Volume tempo-data")]
            grafanavolume[("Named Volume grafana-data")]
            db --- volume
            tempo ---|"/var/tempo"| tempovolume
            grafana ---|"/var/lib/grafana"| grafanavolume
            engine -. verwaltet .-> pod
            engine -. verwaltet .-> monitoring
        end
        cli -->|"Podman-Befehle"| engine
        browser -->|"Windows-Loopback"| moninfra
        browser -->|"127.0.0.1:5001"| mlflow
        cli -->|"evaluate · 127.0.0.1:5001"| mlflow
        tempoconfig -->|"schreibgeschützt eingebunden"| tempo
        grafanaconfig -->|"schreibgeschützt eingebunden"| grafana
        cli -->|"127.0.0.1:5600 / 5500"| infra
        cli -->|"127.0.0.1:5432"| infra
        cli -->|"127.0.0.1:5000"| infra
        cli -->|"localhost:11434"| ollama
        rag -->|"ermittelte Windows-Adresse:11434"| ollama
        ollama --- models
    end
```

Im Referenzaufbau läuft der Podman-Client auf Windows. Die Container-Engine muss innerhalb der WSL2-Machine laufen und Images, Containerdateisysteme und Named Volumes verwalten. Ollama wird als externer Windows-Prozess bereitgestellt.

Ein Pod ist eine Gruppe von Containern mit gemeinsamer Netzwerkumgebung. Deshalb erreichen sich die Dienste in `vectorpod` über `127.0.0.1`, obwohl sie in getrennten Containern laufen. Der Infrastrukturcontainer hält diese Umgebung und die Portzuordnungen. `localhost` aus PowerShell bezeichnet dagegen Windows. Die veröffentlichten Ports erlauben den Zugriff vom Windows-Host auf die Dienste in der Machine.

Der Standardaufbau benötigt keine GPU. Der optionale Reranker läuft im selben Pod wie die RAG-API und ist für sie über `RERANKER_URL=http://127.0.0.1:5000/rerank` erreichbar. Ein optionaler WSL-GPU-Start reicht `/dev/dxg` und `/usr/lib/wsl/lib` an diesen Container weiter; Voraussetzungen und Startvariante stehen im README. Die Standard-Testfixture reicht keine GPU durch.

## 7.2 Container und Images

| Ausführungseinheit | Image / Quelle | Platzierung und Konfiguration |
|---|---|---|
| `vectordb` | `localhost/vectordb:local`, [Dockerfile](../Vector/Dockerfile), per Digest fixiertes Basisimage mit PostgreSQL 17 und pgvector 0.8.0 | In `vectorpod`, Datenbank `vector_db`, Beispielbenutzer `admin`. |
| `vector-api` | `localhost/vectorapi:local`, [Dockerfile.api](../Vector/Dockerfile.api) | In `vectorpod`; `DB_HOST=127.0.0.1`, `DB_PORT=5432`, weitere Zugangsdaten über Umgebungsvariablen. |
| `rag-api` | `localhost/rag-api:local`, [Dockerfile](../rag/Dockerfile) | Im gemeinsamen Aufbau in `vectorpod`; `VECTOR_API_URL=http://127.0.0.1:5500/search`. Ollama-Adresse automatisch oder über `OLLAMA_BASE_URL`. |
| `reranker`, optional | `localhost/reranker:local`, [Dockerfile](../reranker/Dockerfile) | In `vectorpod`. Das Standardmodell `cross-encoder/ms-marco-MiniLM-L6-v2` wird beim Build heruntergeladen. |
| `tempo` | `localhost/rag-tempo:2.9.0-healthcheck`, [Dockerfile auf Basis des offiziellen Tempo-Images](../monitoring/Dockerfile.tempo) | Im [Monitoring-Pod](#76-monitoring-pod). |
| `loki` | `docker.io/grafana/loki:3.7.0` | Im [Monitoring-Pod](#76-monitoring-pod). |
| `alloy` | `docker.io/grafana/alloy:v1.22.1` | Im [Monitoring-Pod](#76-monitoring-pod). |
| `grafana` | `docker.io/grafana/grafana`, [offizielles Grafana-OSS-Image](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/) | Im [Monitoring-Pod](#76-monitoring-pod). |
| `mlflow` | MLflow Tracking Server | Eigenständiger [Tracking-Container](#77-mlflow-tracking) in der Podman-Machine. |
| Ollama | Installierte Windows-App | Außerhalb von WSL/Containern; persistente Benutzervariable `OLLAMA_HOST=0.0.0.0:11434`. |
| Dokumentimport | Python-Dateien im Repository | Auf Windows, mit HTTP-Zugriff auf Ollama und die veröffentlichte Vector-API. |
| Abfrage- und Analysewerkzeuge | Python-Dateien im Repository | Auf Windows, mit HTTP-Zugriff auf die veröffentlichte RAG-API. |

[build_image.py](../scripts/build_image.py) baut die API-Images aus temporären Kontexten mit explizit ausgewählten Dateien des jeweiligen Dienstes und aus `rag_common`. Der Datenbank-Build kopiert `Vector/init.sql` in das PostgreSQL-Image.

Die Images müssen Anwendungscode und Python-Abhängigkeiten enthalten. Wird Anwendungscode geändert, sind das betreffende Image neu zu bauen und der Container daraus neu zu erstellen. Der Referenzaufbau sieht nach einem Host-Neustart einen manuellen Pod-Start vor. [Einrichtung und Start](../README.md#lokalen-stack-starten)

Die Vector-API muss vor PostgreSQL starten können. Bis zur Datenbankbereitschaft meldet `GET /actuator/health` HTTP 503. Nach dem Start oder Wiederanlauf der Datenbank muss die API bei späteren Anfragen ohne eigenen Neustart erneut eine Verbindung aufbauen können.

Podman prüft die drei API-Container über den jeweils im Image definierten HTTP-Healthcheck. Die Prüfung verwendet `/actuator/health` auf dem lokalen Dienstport und erwartet `UP`. Sie läuft alle 30 Sekunden mit einem Zeitlimit von fünf Sekunden. Drei aufeinanderfolgende Fehlschläge nach der Startfrist führen zu `unhealthy`. Die Startfrist beträgt für die Vector- und RAG-API 30 Sekunden und für den Reranker zehn Minuten, damit das Modell geladen werden kann.

## 7.3 Ports und Netzwerkgrenzen

Die Tabelle legt die internen Dienstports und die veröffentlichten Windows-Hostports fest. Hostports werden am jeweiligen Pod veröffentlicht. [Startbefehle für den fachlichen Stack](../README.md#vector-datenbank-und-api-starten)

| Dienst | Port des Dienstes | Veröffentlichter Windows-Hostport | Nutzung |
|---|---|---|---|
| PostgreSQL | 5432/TCP | 5432, am Pod veröffentlicht | Windows-Clients verbinden sich über `127.0.0.1:5432` auf dem Host. Die Vector-API verwendet dieselbe Adresse innerhalb des Pods. |
| Vector-API | 5500/TCP | 5500, am Pod veröffentlicht | Dokumentimport vom Host. RAG im selben Pod nutzt intern Port 5500. |
| RAG-API | 5600/TCP | 5600, am Pod veröffentlicht | Abfrage- und Analysewerkzeuge auf dem Host verwenden `http://127.0.0.1:5600`. |
| Reranker | 5000/TCP | 5000, am Pod veröffentlicht | Optionaler Dienst mit `/actuator/health`, `/actuator/info` und `/rerank`. |
| MLflow | 5000/TCP | `127.0.0.1:5001` am Windows-Host | Tracking-API und Weboberfläche des separaten Containers `mlflow`. |
| Grafana-Weboberfläche | 3000/TCP | 3000, am Monitoring-Pod an `127.0.0.1` gebunden | Browserzugriff vom Windows-Host. [Grafana-Containerdokumentation](https://grafana.com/docs/grafana/latest/setup-grafana/installation/docker/) |
| Tempo-Abfrage | 3200/TCP | Kein Hostport | Grafana fragt Tempo innerhalb des Monitoring-Pods über `http://127.0.0.1:3200` ab. [Tempo-Containerdokumentation](https://grafana.com/docs/tempo/latest/docker-example/) |
| Tempo-Trace-Empfang | 4318/TCP | Kein Hostport | Die instrumentierten APIs in `vectorpod` exportieren Traces per OTLP/HTTP über das gemeinsame interne Podman-Netz zum Monitoring-Pod. [Tempo-Containerdokumentation](https://grafana.com/docs/tempo/latest/docker-example/) |
| Loki HTTP und gRPC | 3100/TCP und 9096/TCP | Kein Hostport | Alloy sendet Logs und Grafana fragt sie über HTTP am Loopback des Monitoring-Pods ab. |
| Alloy HTTP | 12345/TCP | Kein Hostport | Status und Diagnose am Loopback des Monitoring-Pods. |
| Windows-Ollama | 11434/TCP | Kein Podman-Mapping | Windows-Aufrufe über `localhost`; Container über erreichbare Windows-Adresse. |

Die veröffentlichten Hostports der Container in `vectorpod` müssen an diesem Pod an `127.0.0.1` gebunden sein. Ollama muss für die vorgesehenen Aufrufer auf dem Host und im Container erreichbar sein. Für seine Netzwerkfreigaben ist der Betreiber des Modelldienstes zuständig.

Für Ollama kann die RAG-API einen erreichbaren Endpunkt ermitteln oder eine explizite `OLLAMA_BASE_URL` verwenden. Die Adresse der Vector-API wird über `VECTOR_API_URL` konfiguriert. Die [Laufzeitsicht](6-laufzeitsicht.md#63-ollama-endpunkt-ermitteln) beschreibt die Endpunktauswahl.

## 7.4 Persistente Daten und Lebensdauer

| Daten / Artefakte | Speicherort | Verhalten bei Container-Neuerstellung |
|---|---|---|
| PostgreSQL-Daten des README-Aufbaus | Named Volume `pgvector-data`, eingebunden auf `/var/lib/postgresql/data`; `PGDATA=/var/lib/postgresql/data/pgdata` | Bleiben erhalten, solange das Volume erhalten und wieder eingebunden wird. |
| Ollama-Modellgewichte | Windows-Benutzerprofil, üblicherweise `.ollama/models`; eine eigene Ollama-Modellpfadkonfiguration kann abweichen | Unabhängig von RAG-/Datenbankcontainern. |
| Reranker-Standardmodell | Modellcache im gebauten Reranker-Image | Im selben Image erneut verfügbar; der README-Start richtet kein eigenes Modellvolume ein. Zusätzliche Laufzeitdownloads können im Containerdateisystem liegen. |
| RAG- und Vector-API-Code | Images bzw. daraus erzeugte Container | Keine eigenen Datenvolumes im dokumentierten Start; Datenzugriffe gehen an PostgreSQL. |
| Importquelldateien und Zwischenartefakte | Windows-Dateisystem, gemäß Eingabe- und Ausgabepfaden des Imports | Unabhängig von Podman-Volumes. |
| Tempo-Traces | Named Volume `tempo-data`, siehe [Kapitel 7.6](#76-monitoring-pod). | Persistierte Traces bleiben innerhalb der Aufbewahrungsdauer bei erneuter Einbindung des Volumes verfügbar. |
| API-Logs und Lesepositionen | Named Volumes `loki-data` und `alloy-data`, siehe [Kapitel 7.6](#76-monitoring-pod). | Logs und Journal-Lesepositionen bleiben bei erneutem Einbinden der Volumes erhalten. |
| Grafana-Daten | Named Volume `grafana-data`, siehe [Kapitel 7.6](#76-monitoring-pod). | Die gespeicherten Daten bleiben bei erneuter Einbindung des Volumes erhalten. |
| MLflow-Laufdaten und Artefakte | Named Volume `mlflow-data`, eingebunden auf `/var/lib/mlflow`. | SQLite und Artefaktdateien bleiben bei erneuter Einbindung des Volumes erhalten. [MLflow-Tracking](#77-mlflow-tracking) |
| Monitoring-Konfiguration und Dashboard-Dateien | Projekt-Arbeitsverzeichnis, siehe [Kapitel 7.6](#76-monitoring-pod). | Die Dateien bleiben im Arbeitsverzeichnis erhalten und werden erneut eingebunden. |

`init.sql` darf nur bei der Initialisierung eines leeren PostgreSQL-Datenverzeichnisses ausgeführt werden. Bestehende Datenvolumes sind bei Pod-Neuaufbau und Containerwechsel zu erhalten und wieder einzubinden. Schemaänderungen an Bestandsdaten benötigen einen eigenen Migrationsweg mit Datensicherung. [Such- und Speicherregeln](5-3-3-vector-api-und-datenhaltung.md#regeln-für-speicherung-und-suche) · [Datenbankschema und Wiederherstellung](../README.md#datenbankschema-und-wiederherstellung)

## 7.5 Isolierte Testverteilung

Die pytest-Fixture muss pro Sitzung einen separaten Pod `rag-test-<id>`, ein Volume `rag-test-data-<id>` und Container mit derselben eindeutigen Kennung bereitstellen. PostgreSQL und Vector-API gehören zur Standardintegration. RAG-API und Reranker kommen je nach Testoption hinzu. Veröffentlichte Testports müssen dynamisch vergeben und an Loopback gebunden sein.

| Ressource | Testkonfiguration |
|---|---|
| PostgreSQL | Intern Port 5432, kein veröffentlichter Hostport; eigenes Testvolume am gleichen Datenpfad wie im regulären Container. |
| Vector-API | Intern 5500, dynamischer Hostport. |
| RAG-API, optional | Intern 5600, dynamischer Hostport; Suche über `127.0.0.1:5500` im Test-Pod. |
| Reranker, optional | Intern 5000, dynamischer Hostport. |
| Ollama | Weiterhin Windows-Hintergrund-App, mit Betrieb geteilt; kein Test-Modellvolume und kein Test-Ollama-Container. |
| Images | Eindeutige Tags `test-<id>`; Buildcache kann gemeinsam verwendet werden. |

Die Fixture liest die zugewiesenen Hostports am Infrastrukturcontainer aus. Deshalb können Teststack und regulärer Stack mit ihren festen Ports parallel laufen. Testdaten werden nur in der Testdatenbank gespeichert. Ollama-Rechenleistung und Modellzustand werden gemeinsam genutzt; Tests können daher die Laufzeiten regulärer Modellanfragen beeinflussen.

Mit aktiviertem Test-Monitoring hängt der isolierte Test-Pod zusätzlich am Netz `rag-monitoring` und exportiert seine Traces an den vorhandenen Monitoring-Pod. Der Testlauf verwendet eine eigene Datenbank. Die Monitoring-Container und ihre Volumes bleiben außerhalb des Lebenszyklus der Test-Fixture. [Testlauf mit Monitoring](../README.md#monitoring-pod-starten)

Nach dem Lauf werden die eigenen Container, der Pod, das Testvolume und die Test-Image-Tags entfernt. `--keep-podman` erhält diese Ressourcen zur Diagnose. Bestehende Betriebscontainer und Datenvolumes werden nicht zum Testziel umgewidmet. Optionen und fachliche Testgrenzen stehen im [Testkonzept](8-1-testkonzept.md).

## 7.6 Monitoring-Pod

In der lokalen Podman-Machine laufen Tempo, Grafana, Loki und Alloy als separate Container im gemeinsamen Monitoring-Pod. RAG-API, Vector-API und optionaler Reranker laufen in `vectorpod`. Der Monitoring-Pod kann unabhängig von `vectorpod` gestartet und gestoppt werden.

| Container im Monitoring-Pod | Persistentes Podman-Volume | Schreibgeschützte Dateieinbindung aus dem Projekt-Arbeitsverzeichnis |
|---|---|---|
| Tempo | `tempo-data` unter `/var/tempo` | Tempo-Konfiguration |
| Loki | `loki-data` unter `/loki` | Loki-Konfiguration |
| Alloy | `alloy-data` unter `/var/lib/alloy/data` | Alloy-Konfiguration |
| Grafana | `grafana-data` unter `/var/lib/grafana` | Provisionierungsdateien für Tempo und Loki sowie Definitionen der vorbereiteten Dashboards |

Die Named Volumes liegen in der Podman-Machine und werden bei einer Neuerstellung wieder eingebunden. Alloy liest das Journal der VM über schreibgeschützte Einbindungen von `/var/log/journal`, `/run/log/journal` und `/etc/machine-id`. Die API-Container verwenden den Podman-Logtreiber `journald`. Loki hält Logs sieben Tage vor. Alloy berücksichtigt beim Einlesen Journaleinträge mit einem Alter von bis zu 24 Stunden. [Datenerhalt bei Container-Neuerstellung](#74-persistente-daten-und-lebensdauer)

Beide Pods sind für den Trace-Export an ein gemeinsames internes Podman-Netz angeschlossen. Grafana erreicht Tempo und Loki über den Loopback des Monitoring-Pods. Der Windows-Host erreicht die Grafana-Oberfläche über den dort veröffentlichten Loopback-Port. [Ports und Netzwerkgrenzen](#73-ports-und-netzwerkgrenzen)

Podman prüft im Monitoring-Pod alle 30 Sekunden Grafanas `/api/health` über Port 3000 und Tempos `/ready` über Port 3200. Grafana verwendet das im Image enthaltene `curl`. Das abgeleitete Tempo-Image enthält BusyBox für die HTTP-Abfrage innerhalb des Tempo-Containers.

Zuständigkeiten und Datenhaltung beschreibt [Kapitel 5.3.5](5-3-5-monitoring.md#535-monitoring).

## 7.7 MLflow-Tracking

Der Container `mlflow` läuft separat vom fachlichen Pod und vom Monitoring-Pod. Die auf dem Windows-Host ausgeführte [evaluate-CLI](5-3-6-evaluate.md#536-evaluate) nutzt die Tracking-API unter `http://127.0.0.1:5001` für Veröffentlichung und Rückleseabgleich. Unter derselben Basisadresse steht dem Browser die Vergleichsansicht zur Verfügung. Der [MLflow-Tracking-Server](5-3-7-mlflow.md#537-mlflow) speichert die übermittelten Laufdaten und Artefakte und stellt sie für den späteren Abruf bereit.

Das Named Volume `mlflow-data` liegt in der Podman-Machine. Es enthält unter `/var/lib/mlflow/mlflow.db` die SQLite-Datenbank für Experimente, Laufstatus, Parameter und Messwerte. Unter `/var/lib/mlflow/artifacts` liegen die vom Tracking-Dienst gespeicherten Laufartefakte. Beim Ersatz des Containers wird dasselbe Volume mit denselben Pfaden erneut eingebunden. Für die Wiederherstellung werden SQLite-Datenbank und Artefaktverzeichnis gemeinsam gesichert.

Der Abruf gespeicherter Ergebnisse bleibt bei gestopptem `vectorpod` verfügbar. [ADR 9.12](9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen) · [FUE-07](10-qualitaetsanforderungen.md#funktionale-eignung)
