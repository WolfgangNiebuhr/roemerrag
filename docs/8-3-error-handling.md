<!--

purpose: "Gemeinsame Regeln für Fehlererkennung, Fehlerübersetzung und Diagnose an Dienst- und Werkzeuggrenzen."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Geltungsbereich und Verantwortlichkeiten je Schicht erklären. Gemeinsame Regeln für Fehlerantworten, Fehlerklassen, Zeitbudgets und Diagnoseregeln zentral pflegen."
  - "Die fachlichen und technischen Vorgaben für Fehlerbehandlung und Diagnose als Soll beschreiben. Konkrete Fehlerabläufe in Kapitel 6 und Prüfverfahren in Kapitel 8.1 beschreiben."
  - "Gültige Änderungen direkt einarbeiten. Datierte Nachträge sowie Änderungs-, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md pflegen."

-->

# 8.3 Übergreifendes Error-Handling

Dieses Querschnittskonzept legt die Regeln für Fehlerbehandlung und Diagnose in RAG-API, Vector-API, Reranker sowie unterstützten Import- und Analysewerkzeugen fest. Bausteine und Teststufen beschreiben die [Bausteinsicht](5-0-bausteinsicht.md) und das [Testkonzept](8-1-testkonzept.md).

## 8.3.1 Ziele und Verantwortlichkeiten

Die [Lösungsstrategie](4-loesungsstrategie.md#erweiterbarkeit) begründet die Trennung der Zuständigkeiten, auf der die Fehlerübersetzung an den Dienst- und Werkzeuggrenzen beruht.

Fehler werden an ihrer Ursache eingeordnet, mit ihrem Verarbeitungsschritt versehen und an HTTP- beziehungsweise CLI-Grenzen einheitlich ausgegeben. Technische Ausfälle müssen von fachlichen Ergebnissen unterscheidbar bleiben, damit Evaluationen keine fehlgeschlagenen Verarbeitungsschritte als erfolgreiche Versuche werten.

- Die HTTP-Endpunkte prüfen JSON-Struktur, Pflichtfelder, Typen, Wertebereiche, widersprüchliche Aliasangaben und Vektoren vor Modell- oder Datenbankzugriffen. Vektoren müssen die erwartete Dimension, endliche Zahlen und bei Normalisierung eine positive Norm haben. Die Vector-API initialisiert den Pool bei Bedarf beim Transaktionsbeginn nach der Validierung.
- Dienstadapter melden Fehler mit ursachenspezifischen Python-Ausnahmen. Wenn sie eine ursprüngliche Exception übersetzen, bleibt diese durch Exception-Chaining erhalten. Die Flask-Apps ordnen die Ausnahmen an der jeweiligen HTTP-Grenze den öffentlichen Problemtypen zu.
- Die Orchestrierung ergänzt den Schritt, etwa `embedding`, `retrieval`, `generation`, `reranking` oder `storage`, ohne Fehler zu verschlucken.
- Zentrale Flask-Handler erzeugen die HTTP-Fehlerantworten. Ein letzter Auffanghandler protokolliert unerwartete Exceptions und liefert einen neutralen internen Fehler. Bestehende HTTP-Statuscodes und erforderliche Header, etwa `Allow` bei 405, bleiben erhalten.
- Ein kleines gemeinsames Python-Paket enthält Fehlerklassen, Problemtypregister, Serialisierung und Logging-Konventionen. Die Container-Builds müssen dieses Paket explizit bereitstellen.

Für Suchanfragen sind die Metriken `euclidean` und `cosine` zulässig. Eine angegebene Trefferzahl muss eine JSON-Ganzzahl von 1 bis 100 sein. Booleans und Zahlenstrings sind ungültig. Das Eingabefeld `vector` verlangt eine JSON-Zahlenliste mit genau 1024 endlichen Zahlen. Als String übergebene Listen sind ungültig. Bei `cosine` sind Nullvektoren ungültig. Der Reranker erwartet für `documents` eine Liste von Strings. Leere Listen, leere Strings und Strings ausschließlich aus Leerraum sind zulässig. Für `POST /vectors` und PostgreSQL gilt die [Leertextregel für gespeicherten Chunktext](5-3-3-vector-api-und-datenhaltung.md#regeln-für-speicherung-und-suche).

## 8.3.2 HTTP-Fehlerantworten nach RFC 9457

HTTP-Fehlerantworten außerhalb der [Health-Statusmeldungen](#gemeinsame-health--und-info-endpunkte) verwenden [RFC 9457 – Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html), insbesondere Abschnitte 3 bis 5. Das Problemobjekt steht direkt im Body, ohne umschließendes `error`-Objekt. Der Medientyp ist `application/problem+json`.

Das Projektprofil verlangt bei anwendungsspezifischen Fehlern folgende Felder; diese Vollständigkeit ist eine Projektentscheidung, keine generelle Pflicht des RFC:

| Feld | Bedeutung und Projektregel |
|---|---|
| `type` | Absolute, stabile URI als primäre maschinenlesbare Identität des Problemtyps. |
| `title` | Kurze Bezeichnung des Typs; außer bei Übersetzung für denselben Typ konstant. |
| `status` | Numerischer HTTP-Status; muss dem tatsächlich gesendeten Status entsprechen. |
| `detail` | Sichere, verständliche Beschreibung dieses konkreten Fehlers zur Anzeige. Interne Exceptiontexte bleiben im Dienst. Keine maschinelle Auswertung des Textes. |
| `instance` | URI des konkreten Fehlerereignisses, beispielsweise eine eindeutige `urn:uuid:`-URI. Sie setzt keinen abrufbaren Diagnoseendpunkt voraus. |
| `request_id` | Projekterweiterung: Korrelationskennung für den gesamten eingehenden Aufruf und seine Dienstaufrufe. |
| `stage` | Projekterweiterung: betroffener Verarbeitungsschritt. |
| `retryable` | Projekterweiterung: boolescher Hinweis, ob eine spätere Wiederholung sinnvoll sein kann; keine Zusage und keine automatische Retryanweisung. |

Die hier festgelegten Typ-URIs verwenden den absoluten Präfix `urn:rag:problem:`. Sie sind Identifikatoren und nicht abrufbar. Das Register in Abschnitt 8.3.3 dokumentiert ihre Bedeutung. Ein späterer Wechsel zu HTTPS-URIs verändert die Typidentität und ist als Änderung der Fehlerschnittstelle zu behandeln. RFC 9457 erlaubt nicht auflösbare URIs, bevorzugt aber abrufbare Dokumentation.

Beispiel:

```http
HTTP/1.1 504 Gateway Timeout
Content-Type: application/problem+json
X-Request-ID: a74f92

{
  "type": "urn:rag:problem:dependency-timeout",
  "title": "Zeitlimit einer Abhängigkeit überschritten",
  "status": 504,
  "detail": "Die Antwortgenerierung hat das Zeitlimit überschritten.",
  "instance": "urn:uuid:45f139da-6497-4f86-a116-4f3b32be4952",
  "request_id": "a74f92",
  "stage": "generation",
  "retryable": true
}
```

Clients identifizieren Fehler über `type`, werten den HTTP-Status aus und ignorieren unbekannte Erweiterungen. Ein zusätzlicher Fehlercode wird nicht benötigt. Für allgemeine HTTP-Fehler ohne eigene fachliche Bedeutung darf `type: about:blank` verwendet werden; dabei entspricht `title` der zum HTTP-Status empfohlenen Bezeichnung, gegebenenfalls übersetzt.

Validierungsfehler können die Projekterweiterung `errors` enthalten: eine Liste mit `pointer` als JSON Pointer zum betroffenen Bodyfeld und `detail` als Beschreibung. Für Queryparameter wird stattdessen `parameter` verwendet. Beispiel: `{"pointer":"/num_results","detail":"Muss eine positive ganze Zahl sein."}`. Unterschiedliche unabhängige Fehler werden nicht in einem generischen Sammelproblem versteckt; der maßgebliche Fehler bestimmt Typ und Status.

## 8.3.3 Problemtypregister und Statuszuordnung

Die Spalte Typ nennt den Suffix hinter `urn:rag:problem:`. Alle hier definierten Typen verwenden projektweit den angegebenen HTTP-Status.

| Typ | Titel | HTTP | Bedeutung / Wiederholung |
|---|---|---|---|
| `invalid-request` | Ungültige Anfrage | 400 | Fehlende oder ungültige Felder, widersprüchliche Aliase, falsche Dimension oder Metrik. Erst nach Korrektur wiederholen. |
| `not-found` | Ressource nicht gefunden | 404 | Explizit angefragter Chunk fehlt. Kein automatischer Retry. |
| `conflict` | Ressourcenkonflikt | 409 | Anfrage kollidiert mit dem aktuellen Ressourcenzustand. Erst nach Auflösung wiederholen. |
| `dependency-unavailable` | Abhängigkeit nicht verfügbar | 503 | Dienst, Datenbank oder Pool vorübergehend nicht verfügbar. Wiederholung nur bei vorübergehender Ursache. |
| `model-unavailable` | Modell nicht verfügbar | 503 | Laden oder Bereitstellen des benötigten Modells fehlgeschlagen. Fehlende oder inkompatible Konfiguration nicht automatisch wiederholen. |
| `upstream-invalid-response` | Ungültige Antwort einer Abhängigkeit | 502 | Ungültiges JSON, fehlendes Embedding oder Antwort, die die Schnittstellenvorgaben verletzt. Kein automatischer Retry. |
| `dependency-timeout` | Zeitlimit einer Abhängigkeit überschritten | 504 | Wartezeit auf einen aufgerufenen Dienst überschritten. Wiederholung nur bei sicherer Operation. |
| `internal-error` | Interner Fehler | 500 | Unerwarteter Programm- oder Inferenzfehler. Kein automatischer Retry. |

Ein 404 von Ollama ist beispielsweise kein fehlender Chunk: Der Adapter ordnet ihn nach Ursache ein. Unbekannte, vom Client ausdrücklich wählbare Modellkennungen können als ungültige Anfrage behandelt werden; ein fehlendes serverseitig benötigtes Modell ist `model-unavailable`. Rohantworten anderer Dienste werden nicht ungeprüft weitergereicht. Deren Request-ID und Ursache bleiben intern nachvollziehbar; der aufrufende Dienst erzeugt ein eigenes Fehlerereignis.

Findet die automatische Ollama-Suche keinen verwendbaren Endpunkt, liefert die RAG-API für Embedding und Generierung `dependency-unavailable` (HTTP 503) mit dem Detail „Ollama ist nicht erreichbar.“ Kandidatenadressen und Probeursachen stehen im internen Log mit Request-ID und Verarbeitungsschritt.

Die RAG-API prüft Providerantworten vor der Weiterverarbeitung. Ollama-Embeddings müssen 1024 endliche Zahlen und eine positive, endliche Norm haben. Ungültige Retrieval-Treffer, fehlende oder ungültige Treffervektoren bei angeforderter Distanzdiagnostik sowie ungültige Reranking- oder Generierungsantworten ergeben `upstream-invalid-response` (HTTP 502).

Der Reranker prüft die Modellscores vor dem Sortieren auf Konvertierbarkeit und Endlichkeit. Für `/process` und `/evaluate/rerank` muss jeder zurückgegebene Treffer vor der `top_k`-Auswahl eine endliche JSON-Zahl als Score enthalten. Ungültige Indizes oder Scores ergeben HTTP 502 mit `stage: "reranking"`. Die Score-Anzahl fällt unter [R-04](11-1-risiken.md#r-04--fehlende-oder-überzählige-scores-beim-reranking).

## 8.3.4 Timeouts und Wiederholungen

### Konfiguration der Zeitlimits

Die Werte in der Tabelle sind Standardwerte in Sekunden. Die Umgebungsvariablen gelten im jeweils aufrufenden Prozess. HTTP-Verbindungs- und Lesezeitlimits gelten pro Aufruf. Das Lesezeitlimit von Requests begrenzt die Wartezeit auf Daten am Socket.

| Aufrufender Prozess | Umgebungsvariable | Standard (s) | Geltungsbereich |
|---|---|---:|---|
| RAG-API, `interact.py`, `analyze.py` | `RAG_CONNECT_TIMEOUT` | 5 | HTTP-Verbindungsaufbau |
| RAG-API | `RAG_EMBEDDING_TIMEOUT` | 300 | Lesen der Embedding-Antwort |
| RAG-API | `RAG_RETRIEVAL_TIMEOUT` | 60 | Lesen der Antwort der Vector-API |
| RAG-API | `RAG_RERANKING_TIMEOUT` | 600 | Lesen der Reranker-Antwort |
| RAG-API | `RAG_GENERATION_TIMEOUT` | 600 | Lesen der Antwort des Generierungsmodells |
| `interact.py`, `analyze.py` | `RAG_CLI_TIMEOUT` | 1800 | Lesen der RAG-API-Antwort |
| Importpipeline und `Ingest.enrich` | `IMPORT_CONNECT_TIMEOUT` | 5 | HTTP-Verbindungsaufbau |
| Importpipeline und `Ingest.enrich` | `IMPORT_KEYWORD_TIMEOUT` | 120 | Lesen der Ollama-Chat-Antwort |
| Importpipeline | `IMPORT_EMBED_TIMEOUT` | 300 | Lesen der Embedding-Antwort |
| Importpipeline | `IMPORT_STORE_TIMEOUT` | 60 | Lesen der Vector-API-Antwort beim Speichern und Bereinigen |

Die automatische Ollama-Ermittlung in der RAG-API verwendet ein festes Socket-Zeitlimit von drei Sekunden je Probe. Die Vector-API setzt für PostgreSQL feste Zeitlimits von jeweils drei Sekunden für Verbindungsaufbau, SQL-Anweisungen und Sperrwartezeit.

### Wiederholungen

Die RAG-API wiederholt Embedding, Retrieval und Reranking bei einem Verbindungsfehler oder Timeout höchstens einmal nach 100 Millisekunden plus bis zu 100 Millisekunden Zufallsanteil. Für HTTP-Fehler und Generierung ist keine automatische Wiederholung vorgesehen. Ollama kann nach einem Timeout weiter generieren. Die CLI und die Importpipeline wiederholen ihre HTTP-Aufrufe nicht automatisch. Auch die Vector-API wiederholt Schreiboperationen nicht automatisch. Ein Timeout beim Schreiben lässt den Ausgang der Operation offen.

Für den Status der RAG-API ist der letzte HTTP-Aufrufversuch maßgeblich. Läuft er in ein Timeout, antwortet die API mit HTTP 504 und `dependency-timeout`. Scheitert der Verbindungsaufbau, antwortet sie mit HTTP 503 und `dependency-unavailable`. Beim Generierungs-Timeout bleibt `retryable` auf `false`.

Nach einer fehlgeschlagenen Poolinitialisierung der Vector-API kann eine spätere gültige Anfrage einen neuen Initialisierungsversuch auslösen. Parallele Anfragen warten dabei nicht auf einen laufenden Initialisierungsversuch.

Automatische Wiederholungen liegen beim zuständigen Adapter und sind auf vorübergehende Ursachen sowie sicher wiederholbare Operationen begrenzt. Schreibwiederholungen setzen gesicherte Idempotenz voraus. Ungültige Requests, Verstöße gegen Schnittstellenvorgaben und Programmfehler werden nicht automatisch wiederholt. Ein begründetes `Retry-After` kann bei HTTP 503 mitgegeben werden.

## 8.3.5 Datenbank und Ressourcenbereinigung

Jeder Datenbankzugriff hat einen eindeutig begrenzten Transaktions- und Verbindungslebenszyklus: bei Erfolg abschließen, bei Fehler explizit zurückrollen, anschließend die Verbindung freigeben. Defekte oder nicht bereinigbare Verbindungen werden geschlossen statt wiederverwendet. Dies gilt auch für Lesetransaktionen.

Upserts erfolgen atomar über `INSERT ... ON CONFLICT DO UPDATE` auf dem bestehenden Schlüssel `(chunk_id, embedding_set_id)`. Der Pool muss zur Nebenläufigkeit des Servers passen. Poolerschöpfung und Nichterreichbarkeit werden kontrolliert behandelt; verzögerter Datenbankstart darf durch spätere Initialisierungsversuche aufgeholt werden. Bereinigung darf den ursprünglichen Fehler nicht verdecken.

Die Vector-API verwendet einen zentralen Transaktionskontext und einen `ThreadedConnectionPool` mit höchstens zehn Verbindungen. Die interne ID bleibt bei einem Upsert stabil. Poolerschöpfung ergibt HTTP 503.

## 8.3.6 Fachliche Ergebnisse und Importabschluss

Eine leere Suchtrefferliste ist ein erfolgreiches fachliches Ergebnis. Die RAG-API beendet dann die Verarbeitung ohne Generierung mit HTTP 200, `status: "no_context"`, `chunks: []` und einer kontrollierten Ablehnungsantwort. Nicht ausgeführte Generierungsmetriken werden als nicht vorhanden gekennzeichnet, nicht als gemessene Nullwerte. Ein Retrievalausfall darf niemals in eine leere Trefferliste umgewandelt werden.

Modell- und Strategiefallbacks sind nur ausdrücklich konfiguriert zulässig. Ein Ergebnis weist die tatsächlich verwendeten Modelle, Varianten und eine mögliche Degradierung aus, damit Evaluationen vergleichbar bleiben.

Treffer werden vor der Kontextbildung vollständig validiert. Leere Texte entfallen anschließend aus Kontext und Quellliste. Bestehen alle Treffer aus leeren Texten, gilt ebenfalls `no_context`. Nicht verfügbare Einzelmetriken sind `null`, gemessene Nullwerte bleiben `0`. Tokenzahlen müssen nichtnegative Ganzzahlen sein. Ein nichtleerer Kontext allein garantiert keine fachlich beantwortbare Frage.

Die Evaluationsendpunkte verwenden dieselben Problem-Details-Regeln und Provideradapter wie `/process`. Reranking und Generierung behandeln die übergebenen Treffer als Client-Eingaben. Fehlende Chunk-IDs oder ungültige Texttypen ergeben HTTP 400 vor Dienstzugriff. Promptvorlagen erlauben nur `context` und `question` ohne Attributzugriff oder Formatkonvertierung. Leere Trefferlisten ergeben auch bei Einzelschritten `no_context` mit HTTP 200 ohne Provideraufruf.

`interact.py` delegiert die Verarbeitung mit einem Aufruf an die RAG-API. Die CLI meldet HTTP-Fehler mit Schritt, tatsächlichem Status, verständlichen Problemfeldern und vorhandener Request-ID auf stderr. Exitcode `0` steht für Erfolg einschließlich fehlendem Kontext, `1` für Verarbeitungs- oder Exportabbruch und `2` für ungültige Argumente. Ohne Kontext entfallen Export, Reranking und Generierung. Ein leeres Rerankingergebnis unterbindet die Generierung. Argumentfehler werden auf Deutsch ausgegeben. Parameterabkürzungen sind deaktiviert.

Der Import bricht im Standardmodus bei Fehlern ab. Bestätigte Writes bleiben abrufbar. Beim Abbruch gibt die Pipeline Fehlerphase, Fehlerklasse und das passende `--start` für die nächste unbestätigte Chunknummer aus. Die Wiederaufnahme verwendet dieselbe Eingabe und Verarbeitungskonfiguration.

Der Import sendet pro HTTP-Aufruf eine eigene Request-ID. Bei HTTP-Fehlern meldet er Status, bestätigte Request-ID und den verfügbaren Problemtyp. Bei Transportfehlern meldet er die gesendete Request-ID. Die RAG-API prüft die vom Reranker und vom Antwortprovider gemeldeten Modellkennungen und gibt sie bei ausgeführten Schritten aus. Eine fehlende oder abweichende Kennung ergibt HTTP 502. Bei Ollama entspricht ein ausgelassener Tag dem Tag `latest`.

Die Importpipeline liefert `0` bei erfolgreicher Bereinigung, `1` bei Abbruch und `2` bei ungültigen Eingaben. Die Fehlerausgabe geht an stderr.

## 8.3.7 Diagnose und Betriebszustand

Der HTTP-Eingang übernimmt eine gültige `X-Request-ID` oder erzeugt eine neue Kennung. Client-Kennungen bestehen aus 1 bis 128 Zeichen aus `A–Z`, `a–z`, `0–9`, Punkt, Unterstrich und Bindestrich. Die Kennung wird an Abhängigkeiten weitergereicht. Der Antwortheader `X-Request-ID` und das Problemfeld `request_id` enthalten dieselbe Kennung. Pro Dienstfehler entsteht eine eindeutige `instance`.

Strukturierte Logs enthalten Dienst, Request-/Lauf-ID, Fehlerereignis, Verarbeitungsschritt, Problemtyp, Laufzeit und Retryversuch. Stacktraces und Ursachen werden an der verantwortlichen Grenze einmal protokolliert. Zugangsdaten, rohe Upstreamantworten, vollständige Fragen und Dokumenttexte gehören nicht in öffentliche Problemantworten und werden standardmäßig auch nicht geloggt.

Für validierte Aufrufe von `/process` und den drei Evaluationsendpunkten der RAG-API enthält das bestehende Abschlussereignis `http_request` zusätzlich `variant` mit den je Endpunkt wirksamen Versuchseinstellungen und `outcome` mit `ok`, `no_context` oder `error`. Bei einem Abbruch nach der Validierung bleibt die Variante dem Fehlerschritt und dem Problemtyp zugeordnet. Prompts, Treffer, Kontext und Antworten werden für dieses Protokoll nicht gespeichert. Für Validierungsfehler genügt das Abschlussereignis mit dem Fehlerstatus und dem Problemtyp.

Die drei API-Container schreiben ihre Anwendungslogs als JSON-Zeilen auf stderr. Das gemeinsame Format verwendet UTC-Zeitstempel sowie die Dienstnamen `rag-api`, `vector-api` und `reranker`. HTTP-Abschlussereignisse enthalten Methode, Routenvorlage, Status und Dauer. Requestbezogene Ereignisse tragen die Request-ID, Hintergrundereignisse eine ID des Prozesslaufs. Problemtyp und Versuchsnummer werden bei den jeweils relevanten Ereignissen erfasst. Stacktraces enthalten Exception-Klassen und Stackframes ohne freie Exception-Texte. Bei fehlgeschlagener Ollama-Suche enthält `ollama_discovery_failed` die Kandidaten, Versuchsdauern und Probeursachen als Fehlerklasse, Fehlercode oder HTTP-Status.

### Gemeinsame Health- und Info-Endpunkte

RAG-API, Vector-API und Reranker orientieren sich bei Discovery, der Gesamtprüfung und den Laufzeitinformationen am HTTP-Vertrag von Spring Boot Actuator 4.2 mit exponiertem `health` und `info`. Sie verwenden standardmäßig `application/vnd.spring-boot.actuator.v3+json` und unterstützen `Accept: application/json`. Kann kein angebotener Medientyp geliefert werden, antworten sie mit HTTP 406. [Spring Boot Actuator 4.2](https://docs.spring.io/spring-boot/4.2/reference/actuator/endpoints.html)

- `/actuator` liefert unter `_links` absolute Links mit den Relationen `self`, `health` und `info`.
- `/actuator/health` liefert `status`. `DOWN` und `OUT_OF_SERVICE` ergeben HTTP 503. Andere Statuswerte, darunter `UP` und `UNKNOWN`, ergeben HTTP 200. Für den Podman-Betrieb ist die Gesamtprüfung vorgesehen.
- `/actuator/info` liefert HTTP 200 mit den verfügbaren Laufzeitinformationen. Wenn das Image-Buildskript einen UTC-Buildzeitpunkt gesetzt hat, erscheint er als `build.time` im ISO-8601-Format. RAG-API und Reranker lesen ausschließlich lokalen Prozesszustand. Die Vector-API liest zusätzlich die Set-Kennungen aus PostgreSQL.

| Dienst | Status in `/actuator/health` | Laufzeitinformationen in `/actuator/info` |
| --- | --- | --- |
| Vector-API | Prüft per Transaktion den Zugriff auf die erforderlichen Spalten von `vectors`. Wiederholte Aufrufe können den Status nach einem Datenbankwiederanlauf ohne API-Neustart erneut feststellen. | `database.poolInitialized` zeigt, ob der lokale Pool eingerichtet wurde. `embeddingSetIds` enthält bei erfolgreicher Abfrage die eindeutigen, sortierten Set-Kennungen aus `vectors`. Eine leere Tabelle ergibt `[]`. Bei fehlendem Datenbankzugriff entfällt `embeddingSetIds`. |
| Reranker | Lädt beim Prozessstart das Defaultmodell im Hintergrund. Bis zum ersten erfolgreichen Laden meldet er `OUT_OF_SERVICE`, nach einem Ladefehler `DOWN` und bei aktivem Modell `UP`. Ein erfolgreicher Modellzustand bleibt während Inferenz und Modellwechsel erhalten. Eine spätere Rerank-Anfrage kann das Laden erneut versuchen. | `models.active` enthält die Kennung des tatsächlich geladenen Modells oder null. `models.default` enthält das konfigurierte Defaultmodell. |
| RAG-API | Meldet `UP`, sobald die lokale API Anfragen annimmt. | `configuredModels` nennt die Standardmodelle für Embedding, Antwortgenerierung und Reranking. Diese Modelle werden in den jeweiligen Providern geladen. |

Die Vector-API wartet höchstens zwei Sekunden auf das Prüfergebnis und wertet einen Timeout als `DOWN`. Es läuft höchstens eine Datenbankprüfung gleichzeitig. Die [Zeitlimits des Datenbankpools](#834-timeouts-und-wiederholungen) gelten weiterhin. Die beiden Endpunkte des Rerankers warten nicht auf die Inferenzsperre.

## 8.3.8 Abnahmekriterien

Containerfreie Tests prüfen Medientyp, Top-Level-Problemobjekt, Typidentität, Feldtypen, Übereinstimmung von HTTP- und Bodystatus, Erhalt von HTTP-Fehlern und Headern, sichere Meldungen sowie Validierung vor Dienstzugriff. Weitere Tests prüfen Fehlerübersetzung, ungültige Upstreamantworten, Grenzen für Wiederholungen, Korrelationskennungen, leeren Kontext und Import-Teilfehler.

Isolierte Podman-Tests prüfen Rollback und Wiederverwendung nach SQL-Fehlern, atomare parallele Upserts, Pool-/Dienstausfälle, verzögerten Datenbankstart und Readiness. Bestehende Datenbestände und manuell genutzte Volumes bleiben erhalten. Teststufen und Ausführungsoptionen folgen [Kapitel 8.1](8-1-testkonzept.md).
