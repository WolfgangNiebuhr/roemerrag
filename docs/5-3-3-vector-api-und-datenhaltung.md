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

# 5.3.3 Vector-API und Datenhaltung

[Übersicht der zentralen Bausteine](5-3-0-zentrale-bausteine.md)

Die Vector-API initialisiert den `ThreadedConnectionPool` beim ersten Datenbankzugriff. Bei fachlichen Anfragen erfolgt dieser Zugriff nach der Eingabevalidierung. Der Pool umfasst eine bis zehn Verbindungen. Der Transaktionskontext führt Commit oder Rollback aus und verwirft defekte Verbindungen. Einstellungen sind `POSTGRES_DB`, `DB_HOST`, `DB_PORT`, `DB_USER` und `DB_PASSWORD`. [Zeitlimits und Initialisierungsversuche](8-3-error-handling.md#834-timeouts-und-wiederholungen)

`GET /actuator/health` prüft den lesenden Zugriff auf die benötigten Spalten in `vectors` und liefert bei fehlender Bereitschaft oder Poolerschöpfung HTTP 503. `GET /actuator/info` meldet, ob der Verbindungspool initialisiert ist, und listet bei erfolgreicher Abfrage die in `vectors` vorhandenen Embedding-Set-IDs. Bei nicht erreichbarer Datenbank bleiben die verfügbaren Laufzeitinformationen mit HTTP 200 abrufbar. Nach einem Datenbankwiederanlauf kann sich die API ohne Neustart erholen.

| Methode / Pfad | Aufgabe |
|---|---|
| `GET /chunks?embedding_set_id=...` | Zeilen zählen; Antwortfeld `chunks`, Filter optional |
| `GET /chunks/<chunk_id>?embedding_set_id=...` | Einzelnen Chunk aus dem angegebenen Set lesen. Fehlt er in diesem Set, antwortet der Handler mit HTTP 404. `include_vector=true` liefert den gespeicherten Vektor mit. |
| `POST /vectors` | Datensatz anhand von `chunk_id` und `embedding_set_id` per Upsert speichern und interne ID auch bei konkurrierenden Upserts für dasselbe Schlüsselpaar erhalten. HTTP 201 |
| `GET /find?query=...&embedding_set_id=...` | Chunk-IDs im angegebenen Set anhand eines case-insensitiven Musters in `chunktext` (`ILIKE`) finden |
| `DELETE /chunks` | Kanonische Chunknummern in einem Dokument und Set im inklusiven Bereich `from` bis `to` löschen |
| `POST /search` | Suche mit `vector`, `embedding_set_id`, optional `metric`, `num_results` und boolesches `include_vector`; `euclidean` (`<->`) und `cosine` (`<=>`) werden unterstützt, ungültige Metriken liefern HTTP 400 |

Nur die Zählabfrage erlaubt das Weglassen von `embedding_set_id` und zählt dann alle Datensätze. `embedding` wird als zusätzlicher Query-Parameter oder zusätzliches JSON-Feld ignoriert.

Die Flask-Handler validieren die Anfragen und erstellen die HTTP-Antworten. Die Datenbankfunktionen verwalten den Verbindungspool und führen die Abfragen in Transaktionen aus. Bei `POST /search` wählt `search_vector_hits()` den pgvector-Operator und liefert die Treffer als Python-Daten an den Handler. Der Handler gibt pro Treffer `id`, `chunk_id`, `embedding_set_id`, `chunktext` und `distance` aus. Bei `include_vector: true` kommt `vector` hinzu. [Flask-Handler](../Vector/app.py) · [Datenbankfunktionen](../Vector/vector_business.py)

Der JSON-Body für `DELETE /chunks` enthält `document_id` (Dateistamm), `embedding_set_id` und die positive Ganzzahl `from`. `to` ist optional und muss als Ganzzahl mindestens so groß wie `from` sein. Gleiche Grenzen löschen einen einzelnen Chunk. Ohne `to` reicht der Bereich bis zum Ende. IDs im Format `<Dateistamm>-<Nummer ab 1>` werden exakt dem Dokument zugeordnet. HTTP 200 gibt mit `{"deleted": 2}` die Anzahl gelöschter Zeilen an. Ungültige Angaben ergeben HTTP 400.

Die Tabelle `vectors` enthält `id SERIAL PRIMARY KEY`, `chunk_id TEXT NOT NULL`, `embedding_set_id TEXT NOT NULL`, `vector VECTOR(1024)` und `chunktext TEXT NOT NULL`. `embedding_set_id` ist die Variantenkennung, kein numerischer Vektor. `UNIQUE(chunk_id, embedding_set_id)` trennt Importvarianten. Einzelwrites verwenden Upserts und sind nach der jeweiligen Transaktion abrufbar. Die abschließende Bereinigung verwendet eine eigene Transaktion. HNSW-Indizes mit `vector_l2_ops` und `vector_cosine_ops` unterstützen die euklidische Suche und die Cosinus-Suche. Die Vector-API verwendet `embedding_set_id` als Set-Kennung in Anfragen und Antworten. Angeforderte Vektoren werden wie der RAG-Fragevektor als JSON-Zahlenlisten ausgegeben.

Das [Initialisierungsschema](../Vector/init.sql) definiert die Tabelle, ihre Constraints und Indizes für neue Datenbanken. Jede Vektortabelle hat eine feste Dimension. Für eine künftig unterstützte Dimension wird eine eigene Tabelle mit passenden Suchindizes eingerichtet. Die gemeinsame Vektorvalidierung erhält die erwartete Länge vom jeweiligen Aufrufer.

## Regeln für Speicherung und Suche

- **Vektoren.** Die Vector-API prüft beim Schreiben und Suchen vor dem Datenbankzugriff, dass die JSON-Zahlenliste für die aktuelle Tabelle genau 1024 Komponenten enthält und jede Komponente in `float32` endlich darstellbar ist. Beim Schreiben und bei der Cosinus-Suche muss nach der Konvertierung mindestens eine Komponente ungleich null sein. Bei euklidischen Abfragen ist der Nullvektor zulässig. Ungültige Vektoren ergeben HTTP 400 mit einem Fehler am Feld `vector`.
- **Chunktext.** Import, Vector-API, Schema und RAG-Kontextaufbereitung verwenden dieselbe Leertextregel. Ein Chunktext muss mindestens ein Zeichen außerhalb der folgenden Unicode-Codepunkte enthalten: U+0009–U+000D, U+001C–U+0020, U+0085, U+00A0, U+1680, U+2000–U+200A, U+2028–U+2029, U+202F, U+205F und U+3000. Die Vector-API prüft dies vor dem Datenbankzugriff. Ein Datenbank-Constraint erzwingt dieselbe Regel. Nutzbarer Chunktext bleibt einschließlich umgebenden Leerraums für Abruf und Kontextbildung erhalten.
- **HTTP und Persistenz.** In den CRUD- und Textsuchpfaden übersetzt der Handler HTTP-Eingaben und Ausgaben. Die Persistenzoperation kapselt SQL und Transaktion und liefert ein fachliches Ergebnis, etwa einen fehlenden Datensatz. Der Handler bildet daraus die zugesicherte öffentliche Antwort.

Backup und Wiederherstellung erhalten Chunktexte, Vektoren und die Schema-Constraints für zulässige Texte und eindeutige Chunk-IDs je Set. Die Bedienung beschreibt die [Projekt-README](../README.md#datenbankschema-und-wiederherstellung).
