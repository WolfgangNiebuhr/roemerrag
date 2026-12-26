<!--

purpose: "Statische Zerlegung des Systems in Bausteine mit Verantwortlichkeiten, Schnittstellen und Abhängigkeiten."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Das Gesamtsystem auf der obersten Ebene als Whitebox zeigen und seine Bausteine als Blackboxes mit Zweck, Verantwortung und relevanten Schnittstellen erklären. Nur wichtige Bausteine auf weiteren Ebenen verfeinern und auf die Implementierung verweisen."
  - "Interne statische Beziehungen hier pflegen und für externe Systemgrenzen (3), zeitliche Interaktionen (6) und Infrastrukturzuordnung (7) auf die jeweiligen Sichten verweisen."
  - "Bausteine, Verantwortlichkeiten, Abhängigkeiten und Schnittstellen als Soll beschreiben. Implementierungsverweise dienen der Orientierung. Umsetzungsberichte und offene Umstellungspunkte gehören nicht in diese Sicht."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# 5.2 Ebene 1 – Whitebox

[Übersicht der Bausteinsicht](5-0-bausteinsicht.md)

```mermaid
flowchart LR
    client[HTTP-Client] --> rag[RAG-API]
    files[UTF-8-Dateien] --> ingest[Dokumentimport]
    ingest --> ollama[Ollama]
    ingest --> vector[Vector-API]
    rag --> ollama
    rag --> vector
    rag --> rerank[Reranker]
    vector --> db[(PostgreSQL mit pgvector)]
    tools[Lokale Abfrage- und Analysewerkzeuge] --> rag
    references[Referenzfragen als JSON] --> experiment[evaluate]
    experiment -->|Gold-Chunk-Zuordnung vorbereiten| vector
    experiment -->|Evaluationsschritte ausführen| rag
    experiment -->|Laufdaten und Ergebnisse speichern| mlflow[MLflow]
    rag -. Traces .-> tempo[Tempo]
    vector -. Traces .-> tempo
    rerank -. Traces .-> tempo
    rag -. JSON-Logs .-> journal[Podman-Journal]
    vector -. JSON-Logs .-> journal
    rerank -. JSON-Logs .-> journal
    journal --> alloy[Alloy]
    alloy --> loki[Loki]
    grafana[Grafana] -->|Trace-Abfragen| tempo
    grafana -->|Log-Abfragen| loki
    observer[Beobachter] --> grafana
```

| Baustein | Verantwortung | Maßgebliche Implementierung |
|---|---|---|
| Dokumentimport | Chunking, optionale Keyword-Anreicherung, konfigurierbare Embeddings und Speicherung | [pipeline.py](../Ingest/pipeline.py), [chunking.py](../Ingest/utils/chunking.py) |
| RAG-API | Embedding, Retrieval, optionales Reranking, Kontext und Generierung orchestrieren | [app.py](../rag/app.py), [ollama_endpoint.py](../rag/ollama_endpoint.py), [Dockerfile](../rag/Dockerfile) |
| Vector-API | CRUD und Ähnlichkeitssuche über PostgreSQL | [app.py](../Vector/app.py), [Dockerfile.api](../Vector/Dockerfile.api) |
| Vektorspeicher | Chunks, Varianten und Vektoren persistent speichern | [init.sql](../Vector/init.sql), [Dockerfile](../Vector/Dockerfile) |
| Ollama | Embedding-, Antwort- und Keyword-Modelle ausführen | Externer Modelldienst, siehe [Verteilungssicht](7-verteilungssicht.md) |
| Reranker | Frage-Dokument-Paare bewerten und sortieren | [app.py](../reranker/app.py), [Dockerfile](../reranker/Dockerfile) |
| Lokale Werkzeuge | Abfragen und Analysen über die RAG-API, Textsuche über die Vector-API | [interact.py](../interact.py), [analyze.py](../analyze.py) |
| evaluate | Referenzfragen einlesen, Gold-Chunk-Zuordnung vorbereiten und wiederverwenden, Bewertungsdurchläufe steuern und Ergebnisse veröffentlichen | [evaluate-CLI](5-3-6-evaluate.md#536-evaluate) |
| MLflow | Versuchsläufe dauerhaft speichern und in der Standardoberfläche vergleichen | [MLflow](5-3-7-mlflow.md#537-mlflow) |
| Tempo | Traces der instrumentierten APIs entgegennehmen, speichern und zur Abfrage bereitstellen | [Monitoring](5-3-5-monitoring.md#535-monitoring) |
| Alloy | JSON-Anwendungslogs der API-Container aus dem Podman-Journal lesen und an Loki weiterleiten | [Alloy-Konfiguration](../monitoring/api-logs.alloy) |
| Loki | Anwendungslogs speichern und für LogQL-Abfragen bereitstellen | [Loki-Konfiguration](../monitoring/loki.yaml) |
| Grafana | Einzelne Anfragen interaktiv untersuchen und Statistiken in Dashboards darstellen | [Monitoring](5-3-5-monitoring.md#535-monitoring) |

Die Endpunkte validieren und dekodieren ihre Eingaben vor Datenbank- oder Modellzugriffen. Die Vector-API und der RAG-Retrievalschritt verwenden gemeinsame Prüfungen für die [Vorgaben der Vector-Suche](../rag_common/vector_contract.py). Die Ergebnisvalidierung und die Zugriffe auf Provider, Datenbank und Modelle melden Fehler über Python-Ausnahmen ihrer jeweiligen Schicht. Die Flask-Apps ordnen ihnen an der HTTP-Grenze Problemtypen zu. [rag_common/http_errors.py](../rag_common/http_errors.py) erzeugt daraus RFC-9457-Problemantworten mit stabiler Typ-URI und Request-ID. Das [Fehlerkonzept](8-3-error-handling.md) beschreibt die Regeln für Fehlerantworten im Detail.
