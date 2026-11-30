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

Diese Sicht legt die Soll-Topologie für den lokalen Windows-/WSL-Einzelplatzbetrieb im gemeinsamen Pod und für die isolierte Testumgebung fest. Zuständigkeiten, Laufzeitabläufe und Einrichtung beschreiben die [Bausteinsicht](5-bausteinsicht.md), die [Laufzeitsicht](6-laufzeitsicht.md) und die [Projekt-README](../README.md).

## 7.1 Infrastruktur und gemeinsamer Pod

Die Wahl des gemeinsamen Pods ist in [Entscheidung 9.9](9-architekturentscheidungen.md#99-gemeinsamer-pod-für-den-lokalen-betrieb) dokumentiert.

```mermaid
flowchart TB
    subgraph windows["Windows-Host"]
        cli["PowerShell / Podman-Client / Python-Import / pytest"]
        ollama["Ollama-Hintergrund-App · 11434"]
        models[("Ollama-Modelle im Windows-Benutzerprofil")]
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
            volume[("Named Volume pgvector-data")]
            db --- volume
            engine -. verwaltet .-> pod
        end
        cli -->|"Podman-Befehle"| engine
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
| Ollama | Installierte Windows-App | Außerhalb von WSL/Containern; persistente Benutzervariable `OLLAMA_HOST=0.0.0.0:11434`. |
| Dokumentimport | Python-Dateien im Repository | Auf Windows, mit HTTP-Zugriff auf Ollama und die veröffentlichte Vector-API. |
| Abfrage- und Analysewerkzeuge | Python-Dateien im Repository | Auf Windows, mit HTTP-Zugriff auf die veröffentlichte RAG-API. |

[build_image.py](../scripts/build_image.py) baut die API-Images aus temporären Kontexten mit explizit ausgewählten Dateien des jeweiligen Dienstes und aus `rag_common`. Der Datenbank-Build kopiert `Vector/init.sql` in das PostgreSQL-Image.

Die Images müssen Anwendungscode und Python-Abhängigkeiten enthalten. Wird Anwendungscode geändert, sind das betreffende Image neu zu bauen und der Container daraus neu zu erstellen. Der Referenzaufbau sieht nach einem Host-Neustart einen manuellen Pod-Start vor. [Einrichtung und Start](../README.md#lokalen-stack-starten)

Die Vector-API muss vor PostgreSQL starten können. Bis zur Datenbankbereitschaft meldet `GET /actuator/health` HTTP 503. Nach dem Start oder Wiederanlauf der Datenbank muss die API bei späteren Anfragen ohne eigenen Neustart erneut eine Verbindung aufbauen können.

## 7.3 Ports und Netzwerkgrenzen

Die Tabelle legt die internen Dienstports und die veröffentlichten Windows-Hostports im gemeinsamen Aufbau fest. Die Hostports werden am Pod veröffentlicht. [Startbefehle mit Portzuordnungen](../README.md#vector-datenbank-und-api-starten)

| Dienst | Port des Dienstes | Hostport im gemeinsamen Aufbau | Nutzung |
|---|---|---|---|
| PostgreSQL | 5432/TCP | 5432, am Pod veröffentlicht | Windows-Clients verbinden sich über `127.0.0.1:5432` auf dem Host. Die Vector-API verwendet dieselbe Adresse innerhalb des Pods. |
| Vector-API | 5500/TCP | 5500, am Pod veröffentlicht | Dokumentimport vom Host. RAG im selben Pod nutzt intern Port 5500. |
| RAG-API | 5600/TCP | 5600, am Pod veröffentlicht | Abfrage- und Analysewerkzeuge auf dem Host verwenden `http://127.0.0.1:5600`. |
| Reranker | 5000/TCP | 5000, am Pod veröffentlicht | Optionaler Dienst mit `/actuator/health`, `/actuator/info` und `/rerank`. |
| Windows-Ollama | 11434/TCP | Kein Podman-Mapping | Windows-Aufrufe über `localhost`; Container über erreichbare Windows-Adresse. |

Alle veröffentlichten Hostports des Projektstacks müssen am Pod `vectorpod` an `127.0.0.1` gebunden sein. Ollama muss für die vorgesehenen Aufrufer auf dem Host und im Container erreichbar sein. Für seine Netzwerkfreigaben ist der Betreiber des Modelldienstes zuständig.

Für Ollama kann die RAG-API einen erreichbaren Endpunkt ermitteln oder eine explizite `OLLAMA_BASE_URL` verwenden. Die Adresse der Vector-API wird über `VECTOR_API_URL` konfiguriert. Die [Laufzeitsicht](6-laufzeitsicht.md#63-ollama-endpunkt-ermitteln) beschreibt die Endpunktauswahl.

## 7.4 Persistente Daten und Lebensdauer

| Daten / Artefakte | Speicherort | Verhalten bei Container-Neuerstellung |
|---|---|---|
| PostgreSQL-Daten des README-Aufbaus | Named Volume `pgvector-data`, eingebunden auf `/var/lib/postgresql/data`; `PGDATA=/var/lib/postgresql/data/pgdata` | Bleiben erhalten, solange das Volume erhalten und wieder eingebunden wird. |
| Ollama-Modellgewichte | Windows-Benutzerprofil, üblicherweise `.ollama/models`; eine eigene Ollama-Modellpfadkonfiguration kann abweichen | Unabhängig von RAG-/Datenbankcontainern. |
| Reranker-Standardmodell | Modellcache im gebauten Reranker-Image | Im selben Image erneut verfügbar; der README-Start richtet kein eigenes Modellvolume ein. Zusätzliche Laufzeitdownloads können im Containerdateisystem liegen. |
| RAG- und Vector-API-Code | Images bzw. daraus erzeugte Container | Keine eigenen Datenvolumes im dokumentierten Start; Datenzugriffe gehen an PostgreSQL. |
| Importquelldateien und Zwischenartefakte | Windows-Dateisystem, gemäß Eingabe- und Ausgabepfaden des Imports | Unabhängig von Podman-Volumes. |

`init.sql` darf nur bei der Initialisierung eines leeren PostgreSQL-Datenverzeichnisses ausgeführt werden. Bestehende Datenvolumes sind bei Pod-Neuaufbau und Containerwechsel zu erhalten und wieder einzubinden. Schemaänderungen an Bestandsdaten benötigen einen eigenen Migrationsweg mit Datensicherung. [Such- und Speicherregeln](5-bausteinsicht.md#regeln-für-speicherung-und-suche) · [Datenbankschema und Wiederherstellung](../README.md#datenbankschema-und-wiederherstellung)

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

Nach dem Lauf werden die eigenen Container, der Pod, das Testvolume und die Test-Image-Tags entfernt. `--keep-podman` erhält diese Ressourcen zur Diagnose. Bestehende Betriebscontainer und Datenvolumes werden nicht zum Testziel umgewidmet. Optionen und fachliche Testgrenzen stehen im [Testkonzept](8-1-testkonzept.md).
