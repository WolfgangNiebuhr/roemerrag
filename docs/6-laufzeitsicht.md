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

Die RAG-API misst fachliche Schritte in der Pipeline und in der Einzelevaluation mit denselben Grenzen. `retrieval_duration` umfasst Frage-Embedding, Suche und Aufbereitung der Trefferliste. `embedding_duration` weist das enthaltene Frage-Embedding separat aus. `reranking_duration` reicht bis zur geordneten Auswahl und ist bei übersprungenem Reranking null. `generation_duration` reicht von der Kontextbildung bis zur fertigen Antwort im Dienst. `pipeline_duration` umfasst die vollständige fachliche Verarbeitung der RAG-Anfrage.

Eingabevalidierung, optionale Diagnostik, Antwortserialisierung, Übertragung und CLI-Export sind von der Messung ausgenommen. Die Zeiten stehen in ungerundeten Sekunden unter `timings`, auch bei `no_context`. Fehlerantworten enthalten keine Teillaufzeiten.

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

Das Sequenzdiagramm zeigt den Ablauf aus BEO-01 mit festgelegter Ollama-Adresse und aktiviertem Reranking. [BEO-01](10-qualitaetsanforderungen.md#beobachtbarkeit)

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

Falls ein Versuch die Vector-API erreicht, kann ihr Server-Span auch nach dem Timeout aus Aufrufersicht noch erfolgreich enden. Die RAG-API zeichnet für diesen fehlgeschlagenen Transportversuch einen Fehlerspan mit Dauer aus Aufrufersicht auf. Die Versuchskennung verbindet ihn mit einem gegebenenfalls eintreffenden Server-Span. In der Trace-Ansicht bleiben beide Messperspektiven sichtbar. Die Dashboard-Tabelle zeigt pro Versuchskennung eine Zeile und verwendet bei einem Timeout den Fehlerspan der RAG-API. [Zeitlimits und Wiederholungsregeln](8-3-error-handling.md#834-timeouts-und-wiederholungen) · [BEO-03](10-qualitaetsanforderungen.md#beobachtbarkeit)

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

## 6.4 Referenzdatensatz auswerten

### Gold-Chunk-Zuordnung auf Anforderung vorbereiten

```mermaid
sequenceDiagram
    actor Operator as Experimentator
    participant Client as evaluate (prepare-gold)
    participant References as Referenzfragen als JSON
    participant Vector as Vector-API
    participant Artifact as Gold-Chunk-Artefakt

    Operator->>Client: Vorbereitung für Set und Dokumentstand anstoßen
    Client->>References: Ausgewählte Fragenlisten lesen
    References-->>Client: Referenzfragen und Belege
    Client->>Client: Referenzdaten prüfen
    loop Je Beleg
        Client->>Vector: GET /find mit Set-ID und Suchmuster
        Vector-->>Client: Kandidaten-IDs oder technischer Fehler
        Client->>Vector: GET /chunks/<chunk_id> je Kandidat im gewählten Set
        Vector-->>Client: Gespeicherte Chunktexte
        Client->>Client: Vollständige Belegtreffer prüfen
    end
    alt Alle Belegsuchen vollständig
        Client->>Client: Gold-Chunk-IDs je Frage und Belegabdeckung ermitteln
        Client->>Artifact: Referenzinhalte und Zuordnung als versioniertes JSON speichern
        Client-->>Operator: Artefakt zur expliziten Auswahl melden
    else Suchfehler
        Client-->>Operator: Vorbereitung als fehlgeschlagen melden
    end
```

Der Experimentator verwendet einen vollständig importierten Chunkbestand. Änderungen am Referenz- oder Dokumentstand erfordern eine neue Vorbereitung. Die Suche erfasst den gesamten gespeicherten Chunktext einschließlich Anreicherung. Groß- und Kleinschreibung wird ignoriert, zusammenhängender Leerraum zu einem Leerzeichen zusammengefasst. Umlautschreibweisen bleiben erhalten. Wörtliche SQL-Musterzeichen im Beleg behandelt der Client als Text.

Die Belegabdeckung ist der Anteil der Belege mit mindestens einem vollständigen Treffer. Bei einem technischen Suchfehler steht kein Artefakt zur Bewertung bereit. [ADR 9.13](9-architekturentscheidungen.md#913-gold-chunk-zuordnung-als-versioniertes-json-artefakt-speichern)

#### Suchablauf am Mittelmeer-Beleg

Für den Beleg „Rings um das mannigfaltig gegliederte Binnenmeer … siedelten … Voelkerstaemme sich an“ verwendet `prepare-gold` den bestehenden Endpunkt `GET /find` mit der gewählten `embedding_set_id` und folgendem dekodierten Wert für `query`. Mit `...` an denselben Stellen entsteht dasselbe Muster.

```text
%Rings%um%das%mannigfaltig%gegliederte%Binnenmeer%siedelten%Voelkerstaemme%sich%an%
```

Der HTTP-Client kodiert den Parameter für die URL. Das Muster setzt bei Wildcards und Leerraum jeweils `%` und erlaubt so auch Zeilenumbrüche innerhalb einer festen Passage. Es erfasst zusätzlich Chunks mit eingefügten Wörtern. Die Vector-API liefert die zugehörigen Kandidaten-IDs per `ILIKE`.

Ein Zeilenumbruch zwischen „das“ und „mannigfaltig“ wird zu einem Leerzeichen und erhält den Treffer. Ein eingefügtes „sehr“ an derselben Stelle unterbricht die feste Passage und verwirft den Kandidaten. Zwischen „Binnenmeer“ und „siedelten“ sowie zwischen „siedelten“ und „Voelkerstaemme“ sind durch die Wildcards auch längere Einschübe oder leere Übergänge zulässig. Alle festen Passagen müssen in der vorgegebenen Reihenfolge im selben Chunk vorkommen.

### Bewertung ausführen und Lauf veröffentlichen

```mermaid
sequenceDiagram
    actor Operator as Experimentator
    participant Client as evaluate (run)
    participant Artifact as Gold-Chunk-Artefakt
    participant RAG as RAG-API
    participant MLflow

    Operator->>Client: Bewertung mit Konfiguration und gewähltem Artefakt starten
    Client->>Artifact: Zuordnung lesen
    Artifact-->>Client: Referenzinhalte, Herkunft, Set-ID und Gold-Chunk-IDs
    Client->>Client: Format, interne Konsistenz und Set-ID prüfen
    alt Eingaben passen
        loop Je Referenzfrage
            Client->>RAG: POST /evaluate/retrieve
            RAG-->>Client: Geordnete Treffer
            opt Reranking gewählt und Treffer vorhanden
                Client->>RAG: POST /evaluate/rerank mit Treffern und top_k
                RAG-->>Client: Neu geordnete Trefferauswahl
            end
            Client->>RAG: POST /evaluate/generate mit derselben Rangliste bis top_k
            RAG-->>Client: Antwortstatus, Antwort und verwendete Chunk-IDs
            Client->>Client: MRR und Recall aus Rangliste bis top_k und Gold-Chunk-IDs ermitteln
            alt Generierte Antwort vorhanden
                Client->>Client: Quellenblock aus der Generierungsanfrage bilden und mit G-Eval bewerten
            else no_context
                Client->>Client: Frage mit 0 bewerten und no_context mitzählen
            end
            break Technischer Fehler bei einer Frage
                Client-->>Operator: Bewertung abbrechen und betroffene Frage sowie Schritt melden
            end
        end
        Client->>Client: Kennzahlen und Bewertungsstatus je Lauf ermitteln
        Client-->>Operator: evaluate_attempt_id ausgeben
        Client->>MLflow: Lauf als RUNNING mit evaluate_attempt_id anlegen
        MLflow-->>Client: Lauf-ID
        Client->>MLflow: Laufdaten speichern und Konfigurationsartefakt hochladen
        Client->>MLflow: Laufdaten und Konfigurationsartefakt derselben Lauf-ID abrufen
        MLflow-->>Client: Gespeicherte Laufdaten und Konfigurationsartefakt
        Client->>Client: Rücklesedaten mit den erwarteten Werten abgleichen
        alt Speicherung und Rückleseabgleich erfolgreich
            Client->>MLflow: Lauf auf FINISHED setzen
            opt Antwort auf Abschlussaufruf fehlt
                Client->>MLflow: Status derselben Lauf-ID abrufen
                MLflow-->>Client: Gespeicherten Status liefern, falls abrufbar
            end
            alt FINISHED bestätigt
                Client-->>Operator: Erfolgreichen Lauf melden
            else Status technisch nicht feststellbar
                Client-->>Operator: Abschluss unbestätigt mit Lauf-ID und evaluate_attempt_id melden
            else Abschluss fehlgeschlagen
                Client-->>Operator: Fehler mit Lauf-ID melden
            end
        else Übergabe oder Rückleseabgleich fehlgeschlagen
            Client-->>Operator: Fehler mit bekannter Lauf-ID melden
        end
    else Artefakt ungültig oder unpassend
        Client-->>Operator: Eingabefehler melden
    end
```

Der Experimentator prüft die Übereinstimmung des gewählten Artefakts mit dem aktuellen Chunkbestand. Die Referenzinhalte stammen aus dem Artefakt. Vor der Bewertung gleicht der Client das erwartete Embedding-Modell mit der RAG-API ab. [JSON-Versuchskonfiguration](5-bausteinsicht.md#json-versuchskonfiguration)

Für MRR und Recall@k zählt bei Reranking dessen sortierte Ausgabe, sonst die Retrieval-Reihenfolge. Der Client begrenzt die Liste auf `top_k` und verwendet sie in derselben Reihenfolge auch für die Generierung. `top_k` bestimmt die Recall-Grenze. Kürzere Listen gehen mit allen vorhandenen Treffern ein. Der Nenner für Recall ist die Gesamtzahl der Gold-Chunk-IDs der Frage. Eine bewertbare Frage ohne Gold-Treffer trägt null zu beiden Mittelwerten bei. Fragen ohne Gold-Chunk bleiben aus beiden Mittelungen ausgeschlossen. Sind keine Fragen bewertbar, erhalten beide Kennzahlen den Status „nicht bewertbar“. [EVAL-09](../requirements/EVAL-09.md)

Für generierte Antworten übergibt `evaluate` Frage, Soll-Antwort, Ist-Antwort und den tatsächlich verwendeten Quellenkontext an G-Eval. Der Laufwert mittelt die Fragewerte einschließlich der gemessenen Nullen bei `no_context` über alle Referenzfragen. Die CLI übergibt die Anzahl dieser Fälle als `no_context_count` an MLflow. Der gespeicherte Wert ist dort unter **Metrics** sichtbar. G-Eval bewertet mit einer festen Rubrik und `gemma4:e4b` über den lokalen Ollama-Dienst. [ADR 9.14](9-architekturentscheidungen.md#914-answer-correctness-mit-g-eval-bewerten)

[CLI-Beispiel](../README.md#referenzdatensatz-mit-evaluate-auswerten) · [CLI-Fehler und Neustart](5-bausteinsicht.md#technische-fehler-und-neustart) · [Unvollständige Tracking-Läufe](5-bausteinsicht.md#unklare-laufanlage-und-unvollständige-läufe)

Die Qualitätsszenarien prüfen die Wiederverwendung der Zuordnung (FUE-04) und die Neuzuordnung nach Wiederholungsimport (FUE-05). [Funktionale Eignung](10-qualitaetsanforderungen.md#funktionale-eignung).

### Abgeschlossene Läufe vergleichen

Der Experimentator öffnet das gewünschte Experiment in MLflow, grenzt dessen Laufübersicht auf `FINISHED` ein, markiert die gewünschten Läufe und öffnet **Compare**. Die Ansicht zeigt die gespeicherten Messwerte unter **Metrics** sowie die Parameter, Bewertungsgrundlagen und gegebenenfalls den Status „nicht bewertbar“ unter **Parameters**. Unterschiedliche Recall-Grenzen erscheinen als eigenständige Kennzahlen.

Scheitert die Bewertung einer Frage, meldet die CLI Frage und Schritt. Die Laufanlage beginnt erst nach vollständiger Bewertung. Scheitert die Veröffentlichung oder der Rückleseabgleich, meldet die CLI den Fehler und die Lauf-ID, sofern sie bekannt ist. Ein bereits angelegter Teillauf bleibt außerhalb der Auswahl für den Vergleich. Der Experimentator kann ihn nach Prüfung manuell löschen. Fehlt bei der Laufanlage die Antwort mit der Lauf-ID, wiederholt die CLI die Anlage nicht automatisch. Der Experimentator kann den Lauf anhand des ausgegebenen Tags im betreffenden Experiment suchen.

Fehlt die Antwort auf den Abschlussaufruf, liest die CLI den Status derselben Lauf-ID zurück. Ein bestätigtes `FINISHED` gilt als Erfolg. Ist der Status technisch nicht feststellbar, meldet die CLI den Abschluss als unbestätigt und gibt Lauf-ID und `evaluate_attempt_id` aus. Der Experimentator prüft den Status vor einer möglichen Löschung. Die CLI legt bei dieser Statusklärung keinen weiteren Lauf an. [MLflow-Datenvertrag](5-bausteinsicht.md#mlflow-datenvertrag) · [MLflow-Lauf abschließen](5-bausteinsicht.md#mlflow-lauf-abschließen) · [ADR 9.12](9-architekturentscheidungen.md#912-mlflow-für-experiment-tracking-einsetzen)
