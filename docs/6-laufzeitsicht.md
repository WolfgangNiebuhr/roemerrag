<!--

purpose: "Architekturrelevante Szenarien und Interaktionen der Bausteine zur Laufzeit."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Wenige repräsentative fachliche, externe, betriebliche oder Fehlerabläufe auswählen. Beteiligte Bausteine und die wesentliche Reihenfolge und Wirkung ihrer Interaktionen zeigen."
  - "Bausteinnamen aus Kapitel 5 verwenden. Für statische Zuständigkeiten auf Kapitel 5, für Topologie auf Kapitel 7 und für Setup oder Diagnosebefehle auf die README verweisen."
  - "Laufzeitszenarien als Soll beschreiben. Die beteiligten Bausteine, Bedingungen für Ablaufvarianten und die erwarteten Ergebnisse festlegen."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# 6 Laufzeitsicht – Römer-RAG

Diese Sicht legt die Laufzeitabläufe für Fragebeantwortung, Evaluation, Dokumentimport und die Ermittlung des Modelldienstes fest. Zuständigkeiten stehen in der [Bausteinsicht](5-bausteinsicht.md), Einrichtung und Diagnose in der [Projekt-README](../README.md).

## 6.1 Fragebeantwortung

```mermaid
sequenceDiagram
    participant Client
    participant RAG as RAG-API
    participant Ollama
    participant Vector as Vector-API
    participant DB as PostgreSQL / pgvector
    participant Reranker
    Client->>RAG: POST /process (query, embedding_set_id, metric, num_results, top_k)
    Note over RAG,Ollama: Ollama-Adresse explizit konfigurieren oder automatisch ermitteln
    RAG->>Ollama: POST /api/embed (snowflake-arctic-embed2, truncate false)
    Ollama-->>RAG: Fragevektor
    Note over RAG: Vektor normalisieren
    RAG->>Vector: POST /search (Vektor, Variantenfilter)
    Vector->>DB: Ähnlichkeitssuche
    DB-->>Vector: Treffer
    Vector-->>RAG: Texte und Chunk-IDs
    Note over RAG: Im Retrieval Treffer validieren und leere Texte entfernen
    opt Treffer vorhanden und top_k > 0
        RAG->>Reranker: POST /rerank (Frage, Treffertexte, Modell)
        Reranker-->>RAG: Bewertete Treffer
    end
    alt Kontext nach Trefferauswahl vorhanden
        RAG->>Ollama: POST /api/generate (answer_model, Standard gemma4:e4b, Kontext und Frage)
        Ollama-->>RAG: Antwort und Generierungsmetriken
        RAG-->>Client: response, chunks, metrics (fehlende Einzelwerte null)
    else Kein Kontext
        RAG-->>Client: HTTP 200, no_context, chunks [], metrics null
    end
```

Die CLI muss pro Anfrage genau einmal `/process` aufrufen. Anzeige und lokaler Export liegen bei der CLI. Bei späteren Fehlern erfolgt kein CLI-Export. Ohne `embedding_set_id` verwendet die API das Set `snowflake-arctic-embed2-v2`. Die Treffervalidierung prüft IDs und `chunktext`. Die Antwort enthält die ursprünglichen und ausgewählten Treffer in `retrieved_results` und `selected_results`. Der Zweig `no_context` gilt bei leerem Kontext vor oder nach dem Reranking.

Die API arbeitet synchron. Fehlerantworten nennen den Verarbeitungsschritt und verwenden [Problem Details](8-3-error-handling.md). [Zeitlimits und Wiederholungsregeln](8-3-error-handling.md#834-timeouts-und-wiederholungen)

### Laufzeitmessung

Die API muss mit `time.monotonic()` die Embeddingzeit einschließlich Adressauflösung, Normalisierung und Retries sowie die Retrievalzeit einschließlich Validierung und Textfilterung messen. `timings.pipeline_duration` umfasst die Verarbeitung nach der Eingangsvalidierung bis vor den Aufbau der JSON-Antwort, einschließlich Reranking, Kontextbildung und Generierung. Serialisierung, Übertragung und CLI-Export liegen außerhalb dieser Messung. `timings` steht auch bei `no_context` bereit. Fehlerantworten enthalten keine Teillaufzeiten.

Die Werte stehen in ungerundeten Sekunden. `metrics.generation_duration` stammt aus Ollamas `total_duration` und kann von der serverseitigen Wartezeit abweichen. `metrics.total_duration` ist ein Alias. Fehlende oder ungültige Einzelmetriken werden als `null` ausgegeben.

### Trace einer RAG-Anfrage

Für `POST /process` bildet der HTTP-Server-Span der RAG-API die gesamte Anfrage aus Serversicht ab. Er trägt die in Grafana suchbare Anfrage-ID sowie Gesamtdauer und Abschlussstatus. Die durch Decorators erzeugten Spans der ausgeführten Verarbeitungsschritte liegen darunter. Das folgende Beispiel zeigt die Hierarchie für eine erfolgreiche Anfrage mit Reranking und bereits bekannter Ollama-Adresse.

```mermaid
flowchart TD
    request["RAG-API · Server-Span POST /process"]
    request --> embedding["Verarbeitungsschritt Embedding"]
    request --> retrieval["Verarbeitungsschritt Retrieval"]
    request --> reranking["Verarbeitungsschritt Reranking"]
    request --> generation["Verarbeitungsschritt Generierung"]
    embedding --> embedHttp["RAG-API · Client-Span POST /api/embed"]
    retrieval --> searchHttp["Vector-API · Server-Span POST /search"]
    reranking --> rerankHttp["Reranker · Server-Span POST /rerank"]
    generation --> generateHttp["RAG-API · Client-Span POST /api/generate"]
```

Die RAG-API übergibt den Trace-Kontext des aktiven Verarbeitungsschritts und eine eigene Kennung für jeden HTTP-Versuch. So erscheinen die Server-Spans von Vector-API und Reranker unter dem jeweiligen Schritt und zeigen die Dauer am Ziel. Für Ollama erfasst die RAG-API pro Versuch einen Client-Span mit der Dauer aus Aufrufersicht. Die Verarbeitungsschritte ergänzen Zwischenergebnisse wie Trefferzahlen. Bei einer leeren Suche endet der Trace nach dem Retrieval mit null Treffern und dem erfolgreichen Abschluss der RAG-Anfrage. [Monitoring-Bausteine](5-bausteinsicht.md#535-monitoring) · [ADR 9.10](9-architekturentscheidungen.md#910-monitoring-über-strukturierte-ereignisse)

#### Erfolgreiche Anfrage mit Reranking

Das Sequenzdiagramm zeigt den Ablauf aus BEO-01 mit festgelegter Ollama-Adresse und aktiviertem Reranking. [BEO-01](10-qualitaetsanforderungen.md#beo-01-erfolgreiche-anfrage-verfolgen)

```mermaid
sequenceDiagram
    participant Client as HTTP-Client
    participant RAG as RAG-API
    participant Ollama
    participant Vector as Vector-API
    participant Reranker
    participant Tempo
    participant Grafana

    Client->>RAG: POST /process mit bekannter Anfrage-ID
    Note over RAG: HTTP-Server-Span mit Anfrage-ID starten
    Note over RAG: Embedding-Span und darunter HTTP-Client-Span starten
    RAG->>Ollama: POST /api/embed
    Ollama-->>RAG: Fragevektor
    Note over RAG: Client-Span beenden, Embedding-Erfolg erfassen, Embedding-Span beenden
    Note over RAG: Retrieval-Span starten
    RAG->>Vector: POST /search mit Retrieval-Trace-Kontext und Versuchskennung
    Note over Vector: Eigenen HTTP-Server-Span unter dem Retrieval-Span starten
    Vector-->>RAG: Suchtreffer
    Note over Vector: Server-Span mit Dauer von POST /search abschließen
    Vector-)Tempo: Abgeschlossenen Server-Span exportieren
    Note over RAG: Drei gültige Treffer erfassen und Retrieval-Span beenden
    Note over RAG: Reranking-Span starten
    RAG->>Reranker: POST /rerank mit Reranking-Trace-Kontext und Versuchskennung
    Note over Reranker: Eigenen HTTP-Server-Span unter dem Reranking-Span starten
    Reranker-->>RAG: Bewertete Treffer
    Note over Reranker: Server-Span mit Dauer von POST /rerank abschließen
    Reranker-)Tempo: Abgeschlossenen Server-Span exportieren
    Note over RAG: Zwei ausgewählte Treffer erfassen und Reranking-Span beenden
    Note over RAG: Generierungs-Span und darunter HTTP-Client-Span starten
    RAG->>Ollama: POST /api/generate
    Ollama-->>RAG: Generierte Antwort
    Note over RAG: Client-Span und Generierungs-Span beenden
    RAG-->>Client: HTTP 200 mit Antwort
    Note over RAG: HTTP-Server-Span mit Gesamtdauer und Abschlussstatus beenden
    RAG-)Tempo: Anfrage- und Verarbeitungsspans sowie Client-Spans für Ollama exportieren
    Grafana->>Tempo: Trace anhand der Anfrage-ID suchen und abrufen
    Tempo-->>Grafana: Spans des gemeinsamen Traces
    Note over Grafana: Hierarchie und Laufzeiten auf der Trace-Zeitachse anzeigen
```

Die Retrieval- und Reranking-Spans der RAG-API messen jeweils den gesamten Verarbeitungsschritt. Die HTTP-Laufzeiten der beiden Zielaufrufe stammen aus den separat exportierten Server-Spans von Vector-API und Reranker. Tempo ordnet die Spans über die gemeinsame Trace-ID zu. Die Eltern-Span-IDs bestimmen ihre Position in der Hierarchie. Bis alle Spans vorliegen, kann die Zeitachse in Grafana unvollständig sein.

#### Wiederholung nach einem Timeout

```mermaid
sequenceDiagram
    participant Client as HTTP-Client
    participant RAG as RAG-API
    participant Ollama
    participant Vector as Vector-API
    participant Tempo
    participant Grafana

    Client->>RAG: POST /process
    Note over RAG: HTTP-Server-Span mit Anfrage-ID starten
    Note over RAG: Embedding-Span und darunter HTTP-Client-Span starten
    RAG->>Ollama: POST /api/embed
    Ollama-->>RAG: Fragevektor
    Note over RAG: Embedding-Erfolg erfassen und Spans beenden
    Note over RAG: Retrieval-Span starten
    par Ablauf aus Sicht der RAG-API
        loop Zwei Suchversuche im selben Retrieval-Span
            RAG-)Vector: POST /search mit Trace-Kontext und eigener Versuchskennung
            Note over RAG: Timeout-Ereignis mit Versuchsnummer, Kennung, Dauer und Fehlermeldung
            opt Erster Versuch
                Note over RAG: Wartezeit vor der Wiederholung
            end
        end
        Note over RAG: Retrieval-Span mit Fehlerstatus beenden
        RAG-->>Client: HTTP-Fehlerantwort
        Note over RAG: HTTP-Server-Span mit Fehlerstatus abschließen
        RAG-)Tempo: Abgeschlossene RAG-Spans mit Timeout-Ereignissen exportieren
    and Unabhängige Verarbeitung in der Vector-API
        loop Für jeden Versuch, der die Vector-API erreicht
            Note over Vector: Bei Eingang eigenen Server-Span unter dem Retrieval-Span starten
            Note over Vector: Bei Abschluss des Aufrufs Server-Span beenden
            Vector-)Tempo: Abgeschlossenen Server-Span exportieren
        end
    end
    Grafana->>Tempo: Trace anhand der Anfrage-ID abfragen
    Tempo-->>Grafana: Trace mit beiden Versuchen
```

Die Timeout-Ereignisse liegen am Retrieval-Span. Ihre Dauer wird aus Aufrufersicht gemessen. Der HTTP-Server-Span der RAG-API umfasst beide Versuche und die Wartezeit dazwischen. Die Vector-API exportiert ihren Server-Span beim Abschluss des jeweiligen Aufrufs, unabhängig vom Timeout und vom Abschluss der RAG-Anfrage.

Falls ein Versuch die Vector-API erreicht, kann ihr Server-Span auch nach dem Timeout aus Aufrufersicht noch erfolgreich enden. Die RAG-API zeichnet für diesen fehlgeschlagenen Transportversuch einen Fehlerspan mit Dauer aus Aufrufersicht auf. Die Versuchskennung verbindet ihn mit einem gegebenenfalls eintreffenden Server-Span. In der Trace-Ansicht bleiben beide Messperspektiven sichtbar. Die Dashboard-Tabelle zeigt pro Versuchskennung eine Zeile und verwendet bei einem Timeout den Fehlerspan der RAG-API. [Zeitlimits und Wiederholungsregeln](8-3-error-handling.md#834-timeouts-und-wiederholungen) · [BEO-03](10-qualitaetsanforderungen.md#beo-03-fehler-und-wiederholungen-verfolgen)

### Schrittweise Evaluation

```mermaid
sequenceDiagram
    participant Caller as Aufrufer
    participant RAG as RAG-API
    participant Ollama
    participant Vector as Vector-API
    participant Reranker

    Caller->>RAG: POST /evaluate/retrieve (query, Suchoptionen, optional vector)
    opt Aufrufer übergibt keinen Fragevektor
        RAG->>Ollama: POST /api/embed
        Ollama-->>RAG: Fragevektor
    end
    RAG->>Vector: POST /search mit Fragevektor und Suchoptionen
    Vector-->>RAG: Suchtreffer
    RAG-->>Caller: results mit validierten und gefilterten Treffern

    alt Aufrufer wählt Reranking
        Caller->>RAG: POST /evaluate/rerank (query, results aus Retrieval, Rerankingoptionen)
        opt Treffer vorhanden und top_k > 0
            RAG->>Reranker: POST /rerank mit den übergebenen Treffertexten
            Reranker-->>RAG: Bewertete Treffer
        end
        RAG-->>Caller: results mit der Trefferauswahl
        Note over Caller: results aus /evaluate/rerank für Generate übernehmen
    else Aufrufer überspringt Reranking
        Note over Caller: results aus /evaluate/retrieve direkt für Generate übernehmen
    end

    Caller->>RAG: POST /evaluate/generate (query, gewählte results, Generierungsoptionen)
    alt Kontext vorhanden
        RAG->>Ollama: POST /api/generate mit Frage und Kontext
        Ollama-->>RAG: Generierte Antwort
        RAG-->>Caller: Antwort und verwendete Chunk-IDs
    else Kein Kontext
        RAG-->>Caller: status no_context und Ersatzantwort
    end
```

Die gemessene Retrievalzeit umfasst Suche, Validierung und Textfilterung. Bei `include_distances: true` lädt RAG die gespeicherten Vektoren und berechnet Distanzdiagnosen für die ausgegebenen Treffer nach der Retrievalmessung. `include_query_vector: true` gibt den Fragevektor für Wiederholungsversuche separat aus.

`POST /evaluate/rerank` validiert die Trefferstruktur und übergibt die Texte unverändert in Eingabereihenfolge. `original_index` bezieht sich auf diese Eingabeliste. Die Antwort erhält die Trefferfelder und ergänzt Scores.

`POST /evaluate/generate` berücksichtigt Modellwahl und Promptvorlagen und entfernt leere Treffertexte bei der Kontextbildung. Jeder Evaluationsschritt kann unabhängig wiederholt werden. Zeiten werden je Aufruf gemessen.

## 6.2 Dokumentimport

```mermaid
sequenceDiagram
    participant Operator as Importierender
    participant Import as Dokumentimport
    participant Input as Quelldatei oder Importartefakt
    participant Ollama
    participant Vector as Vector-API
    participant DB as PostgreSQL / pgvector

    Operator->>Import: Import mit Konfiguration und optionalem Start-Chunk beginnen
    Import->>Input: Quelle oder vorbereitetes Artefakt lesen
    Input-->>Import: Text oder vorhandene Chunks
    opt UTF-8-Quelle
        Import->>Import: Text in Chunks zerlegen
    end
    loop Ab dem angegebenen Start-Chunk
        opt Keyword-Anreicherung vorgesehen und noch nicht vorhanden
            Import->>Ollama: Keywords ermitteln
            Ollama-->>Import: Anreicherung
        end
        Import->>Ollama: Embedding für den Chunk erzeugen
        Ollama-->>Import: Vektor oder Fehler
        break Anreicherung oder Embedding fehlgeschlagen
            Import-->>Operator: Abbruch mit Fortsetzungspunkt für --start
        end
        Import->>Vector: POST /vectors mit Chunk, Vektor und Set-ID
        Vector->>DB: Chunk im Set einfügen oder aktualisieren
        Vector-->>Import: Speicherantwort
        break Gültige Speicherbestätigung fehlt
            Import-->>Operator: Abbruch mit Fortsetzungspunkt für --start
        end
        Note over Import: Bei HTTP 201 mit gültiger Bestätigung zum nächsten Chunk wechseln
    end
    Import->>Vector: DELETE /chunks für überzählige Nummern desselben Dokuments und Sets
    Vector->>DB: Überzählige Chunks löschen
    Vector-->>Import: Löschung bestätigen
```

Bei einem Abbruch bleiben bestätigte Chunks abrufbar. Das [Importkonzept](8-4-importkonzept.md) beschreibt Zwischenartefakte, Teilstände und Bereinigung.

Das [Testkonzept](8-1-testkonzept.md#rag-api-cli-und-evaluation) legt die Prüffälle für das Zusammenspiel von Import und Fragebeantwortung fest.

## 6.3 Ollama-Endpunkt ermitteln

```mermaid
sequenceDiagram
    participant RAG as RAG-API
    participant Resolver as Ollama-Resolver
    participant Network as Linux-Routingtabelle
    participant Candidate as Kandidatenadresse

    RAG->>Resolver: Ollama-Basisadresse anfordern
    alt Adresse im Prozesscache vorhanden
        Resolver-->>RAG: Gespeicherte Adresse
    else OLLAMA_BASE_URL vorgegeben
        Resolver->>Resolver: Konfigurierte Adresse übernehmen und speichern
        Resolver-->>RAG: Konfigurierte Adresse
    else Automatische Ermittlung
        Resolver->>Resolver: host.containers.internal als ersten Kandidaten aufnehmen
        opt WSL-Gateways sichtbar
            Resolver->>Network: Sichtbare IPv4-Default-Gateways lesen
            Network-->>Resolver: Adressen und Routing-Metriken
            Resolver->>Resolver: Gateways nach aufsteigender Metrik anhängen
        end
        loop Kandidaten in Reihenfolge bis zur ersten gültigen Modellliste
            Resolver->>Candidate: GET /api/tags
            Candidate-->>Resolver: Antwort oder fehlgeschlagene Probe
            Resolver->>Resolver: Antwort auf gültige Modellliste prüfen
        end
        alt Gültige Modellliste erhalten
            Resolver->>Resolver: Adresse im Prozesscache speichern
            Resolver-->>RAG: Erste verwendbare Adresse
        else Alle Prüfungen fehlgeschlagen
            Resolver-->>RAG: Fehler bei der Adressermittlung
            Note over Resolver: Eine spätere Anfrage kann die Ermittlung erneut auslösen
        end
    end
```

Im Windows-/WSL-Aufbau bezeichnet `localhost` je nach Aufrufer den Windows-Host oder die Netzwerkumgebung des RAG-Containers. Der Container braucht für Ollama außerhalb des Pods eine aus seinem Netz erreichbare Adresse. [Verteilungssicht](7-verteilungssicht.md)

Unter WSL-NAT kann der Windows-Gateway eine aus dem Container erreichbare Adresse des Windows-Hosts bereitstellen. Der [Ollama-Resolver](../rag/ollama_endpoint.py) muss für den RAG-Betrieb und die Vorabprüfung der Ende-zu-Ende-Tests dieselben Auswahlregeln anwenden.

Die automatische Ermittlung beginnt bei `http://host.containers.internal:11434`. Unter WSL stammen weitere Kandidaten aus `/proc/net/route`. Embedding und Antwortgenerierung verwenden dieselbe Basisadresse. Der Cache gilt für die Lebensdauer des Python-Prozesses.

Die Automatik funktioniert nur mit den im Container sichtbaren Routen. Bei einer eigenen Container-Bridge kann deren Gateway statt des Windows-Gateways sichtbar sein. Für solche Netze oder einen entfernten Ollama-Server lässt sich das Ziel über `OLLAMA_BASE_URL` vorgeben. Der Resolver ändert weder Firewallregeln noch Ollamas Netzwerkbindung.
