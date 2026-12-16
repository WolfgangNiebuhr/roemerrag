<!--

purpose: "Gemeinsame Vorgaben für erweiterbare Importstrategien, Artefakte und das Speichern über die Vector-API."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Strategiewahl, Verarbeitungsschritte und ihre Ein- und Ausgaben erklären. Artefakte, Identität, Wiederaufnahme und Abschluss so beschreiben, dass weitere Importvarianten anschließen können."
  - "Die Vorgaben für Importstrategien, Artefakte und den Importabschluss als Soll beschreiben. Bedienbefehle in Ingest/README.md, repräsentative Laufzeitabläufe in Kapitel 6 und begründete Architekturentscheidungen in Kapitel 9 pflegen."
  - "Gültige Änderungen direkt einarbeiten. Datierte Nachträge sowie Änderungs-, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md pflegen."

-->

# 8.4 Variantenfaehiges Importkonzept

Das Importkonzept legt die Vorgaben für einen gemeinsamen Importablauf mit austauschbaren Strategien fest.

Das Konzept baut auf [Error-Handling, Kapitel 8.3](8-3-error-handling.md), dem [Testkonzept](8-1-testkonzept.md) und der [manuellen Set-Zuordnung](8-2-embedding-sets.md) auf.

## 8.4.1 Ziel und Leitentscheidung

Chunking, Textanreicherung und Embedding lassen sich unabhängig voneinander untersuchen. Dafür gilt:

**Ein gemeinsamer Importablauf, austauschbare Strategiefunktionen und explizite Versuchskonfigurationen.**

Bekannte Varianten desselben Algorithmus werden durch Parameter ausgedrueckt. Ein anderer Algorithmus bekommt ein eigenes Python-Modul. Neue Ideen muessen nicht in eine immer groessere Fallunterscheidung oder einen universellen Parametersatz passen. Speicherung, Identitaeten, Fehlerberichte und Wiederaufnahme bleiben Verantwortung des gemeinsamen Ablaufs.

Der Importablauf verwendet Strategiefunktionen und eine explizite Registry. Importwerkzeuge dürfen direkt auf Ollama und die Vector-API zugreifen.

## 8.4.2 Verarbeitungsschritte

```mermaid
flowchart LR
    A[Dokument lesen] --> B[Vorbereiten]
    B --> C[Chunking]
    C --> D[Anreichern]
    D --> E[Gemeinsamen Chunktext bilden]
    E --> F[Embedding berechnen und pruefen]
    F --> G[Import schreiben und pruefen]
    G --> H[Import abschliessen und aktivieren]
```

| Schritt | Eingabe und Ausgabe | Verantwortung |
|---|---|---|
| Lesen | Datei zu Dokument mit Quellkennung, Version und Text | Gemeinsamer Ablauf; UTF-8, nachvollziehbare Quelle |
| Vorbereiten | Dokument zu vorbereitetem Dokument | Vorbereitung erhält das Original. Die Standardstrategie reicht das Dokument unverändert weiter. |
| Chunking | Dokument und Strategieparameter zu geordneten Chunks | Nur Textzerlegung; keine HTTP- oder DB-Aufrufe |
| Anreichern | Chunks zu Chunks mit separater Anreicherung | Strategie: unveränderte Chunks oder Keyword-Anreicherung |
| Textbildung | Quelltext und optionale Anreicherung zu einem gemeinsamen chunktext | Ohne Anreicherung Originalchunk; sonst Anreicherung, Zeilenumbruch und Originalchunk |
| Embedding | Gemeinsamer chunktext zu geprüftem Vektor | `POST /api/embed` mit `truncate: false`, Prüfung genau eines Vektors auf Dimension und endliche Werte, L2-Normalisierung |
| Schreiben/Abschluss | Vollstaendiges Ergebnis zu freigegebenem Import | Identitaet, Fehlerbericht, Vollstaendigkeit, Altlasten und Aktivierung |

Chunking und Anreicherung sind mit `Ingest.chunk` und `Ingest.enrich` einzeln ausfuehrbar. Die Pipeline kann mit vorhandenen Chunk- oder Anreicherungsartefakten beginnen. Ein anderer Embeddingversuch muss vorhandenes Chunking oder eine teure Keywordgenerierung nicht erneut ausfuehren. Lokale Artefakte bilden die Uebergaben; die Aufteilung entspricht dem Gedanken hinter den RAG-Endpunkten `/evaluate/retrieve`, `/evaluate/rerank` und `/evaluate/generate`.

## 8.4.3 Strategieimplementierung und Aufruf

Die Importpipeline wählt Strategiefunktionen über explizite Registries. Rekursives Chunking verwendet die gemeinsamen Funktionen in `Ingest/utils/chunking.py`, die Keyword-Anreicherung den gemeinsamen Prompt in `Ingest/utils/keywords.py`. Die Standardtrennzeichen berücksichtigen Absätze und Sätze. Für lange ungetrennte Passagen gilt ein Zeichen-Fallback. Die Standardwerte sind 1000 Zeichen und 150 Zeichen Überlappung. Versuchskonfigurationen liegen unter `Ingest/experiments`.

Versuche koennen `chunking.parameters.separators` als geordnete Liste literaler Trennzeichen ueberschreiben. Ein optionales leeres Trennzeichen steht ausschliesslich am Ende und aktiviert bei Bedarf den Zeichen-Fallback. Ohne dieses Element koennen Chunks die konfigurierte Groesse ueberschreiten. `Ingest/experiments/snowflake-arctic-embed-v1.json` verwendet die LangChain-Standardtrennzeichen `["\n\n", "\n", " ", ""]`, 1000 Zeichen und 100 Zeichen Overlap. `Ingest/experiments/snowflake-arctic-embed-v2.json` verwendet die Absatz- und Satztrennzeichen ohne Zeichen-Fallback, 1000 Zeichen, 150 Zeichen Overlap, den gemeinsamen Keyword-Prompt mit `gemma3:4b` und normalisierte Embeddings mit `snowflake-arctic-embed2`. Die Konfiguration bildet den Verarbeitungspfad bei erfolgreichen Providerantworten ab. Die Pipeline verwendet ihr eigenes Embedding-Set und bricht beim ersten Fehler ab. Für Artefakte im Format 1 ohne Trennzeichenliste gilt die ursprüngliche Trennzeichenreihenfolge dieses Formats.

Die Pipeline weist unbekannte Strategien und Parameter vor externen Aufrufen zurück. Deterministische Chunker liefern für dieselbe Eingabe dieselbe Reihenfolge. Modellbasierte Chunker dokumentieren ihre Modell- und Zufallsparameter und speichern ihr Ergebnis.

### Vorgaben für Importstrategien

Ein Strategieeintrag verbindet den über die Versuchskonfiguration erreichbaren Namen mit Ausführung, Parameterprüfung und Ergebnisregeln. Einzelstufen und vollständiger Import verwenden denselben Eintrag bei Auswahl, Ausführung und Prüfung kompatibler Artefakte. Ein neuer Strategiename mit eigenen Parametern soll ohne eine zusätzliche Fallunterscheidung in der Orchestrierung nutzbar sein. Interne Promptfunktionen liefern die Werte, die der aktive Anreicherungsaufrufer benötigt.

### Beispiel für einen neuen Chunker

Für einen Versuch mit festen Zeilengruppen liefert die Strategiefunktion jeweils drei aufeinanderfolgende Zeilen als Chunk. Der Parameter `lines_per_chunk` erlaubt andere Gruppengrößen. Ein kürzerer Rest bildet den letzten Chunk.

1. **Algorithmus implementieren.** Lege die Textzerlegung in einem eigenen Python-Modul ab, beispielsweise in `Ingest/utils/fixed_lines.py`.

   ```python
   def fixed_lines(text, *, lines_per_chunk):
       lines = text.splitlines()
       return [
           "\n".join(lines[start:start + lines_per_chunk])
           for start in range(0, len(lines), lines_per_chunk)
       ]
   ```

2. **Parameter prüfen und Strategie registrieren.** Importiere die Funktion in `Ingest/pipeline.py`, definiere die Parameterauflösung und ergänze den bestehenden Eintrag für `recursive` um den neuen Eintrag im Register `CHUNKERS`.

   ```python
   def fixed_lines_parameters(params):
       fields(params, "lines_per_chunk")
       count = params.get("lines_per_chunk", 3)
       require(type(count) is int and count > 0,
               "Expected a positive integer for lines_per_chunk")
       return {"lines_per_chunk": count}


   CHUNKERS = {
       "recursive": ChunkStrategy(recursive, recursive_parameters),
       "fixed-lines": ChunkStrategy(fixed_lines, fixed_lines_parameters),
   }
   ```

3. **Strategie in der Versuchskonfiguration auswählen.** Kopiere eine vollständige Versuchskonfiguration und setze `chunking` wie im folgenden Ausschnitt. Vergib für den Vergleich eine eigene `embedding_set_id` und dokumentiere die Zuordnung vor dem Import. [Embedding-Sets in Kapitel 8.2](8-2-embedding-sets.md)

   ```json
   {
     "chunking": {
       "strategy": "fixed-lines",
       "parameters": {"lines_per_chunk": 3}
     }
   }
   ```

4. **Chunkgrenzen prüfen und importieren.** Wähle die Versuchskonfiguration mit `--config` zunächst bei `Ingest.chunk`. Prüfe in `chunks.json` die Zeilengruppen und die gespeicherten Parameter. Verwende dieselbe Konfiguration mit `Ingest.pipeline` für den Komplettimport oder als Fortsetzung aus dem Chunk-Artefakt. [CLI-Aufrufe](#846-cli) · [Importanleitung](../Ingest/README.md)

## 8.4.4 Versuchskonfiguration

Algorithmus und Versuch sind getrennt. Die Versuchskonfiguration verwendet JSON.

```json
{
  "format_version": 1,
  "name": "recursive-keywords-1000",
  "embedding_set_id": "recursive-keywords-1000-v1",
  "chunking": {
    "strategy": "recursive",
    "parameters": {"size": 1000, "overlap": 150}
  },
  "enrichment": {
    "strategy": "keywords",
    "parameters": {"model": "gemma3:4b", "prompt": "keywords-v1"}
  },
  "embedding": {
    "model": "snowflake-arctic-embed2",
    "dimensions": 1024
  }
}
```

Das Beispiel beschreibt die Keyword-Variante mit einem gemeinsamen Text: Keywords, Zeilenumbruch und Originalchunk werden zusammen eingebettet und als chunktext gespeichert. Derselbe Text wird spaeter fuer Reranking und Antwortgenerierung verwendet. Ohne Anreicherung wird der Originalchunk verwendet. Ein texts-Abschnitt oder eine getrennte Auswahl fuer Suche und Kontext ist nicht vorgesehen. Die beispielhafte Set-ID ist keine Herkunftsaussage ueber bestehende Sets.

Die Zwischenartefakte halten die Strategieparameter der jeweiligen Stufe fest. Bei gleicher Versuchskonfiguration sollen geaenderte Defaults nicht unbemerkt das Ergebnis aendern. Die Konfiguration enthaelt keine Zugangsdaten. Modellrevisionen, Code-/Buildstand und Promptinhalt oder dessen eindeutige Version gehoeren, soweit bekannt, in den Nachweis; ein Modellname allein belegt keine unveraenderlichen Gewichte.

**Abgrenzung zu R-01:** Konfigurationsdateien steuern den lokalen Versuch und validieren Parameter syntaktisch. Sie ersetzen nicht die manuelle Zuordnung zur Set-ID und pruefen keine Konfiguration gegen eine Datenbankregistrierung. Set-IDs werden nicht automatisch berechnet. Die Zuordnung wird weiterhin manuell in Kapitel 8.2 gepflegt; bei geaenderter Verarbeitung wird eine neue Set-ID gewaehlt. Eine automatische Set-Konfigurationspersistenz oder -pruefung benoetigt eine gesonderte Entscheidung zu R-01.

## 8.4.5 Daten und Zwischenergebnisse

Originaltext und Anreicherung bleiben fuer Nachvollziehbarkeit und Wiederverwendung getrennt im lokalen Artefakt erhalten. Fuer die weitere Verarbeitung gibt es jedoch nur einen gemeinsamen Text:

| Inhalt | Bedeutung |
|---|---|
| source_text | Unveraenderter Text des Chunks nach dokumentierter Vorbereitung |
| enrichment | Getrennte Keywords, Zusammenfassung oder andere Anreicherung; bei keiner Anreicherung leer |
| chunktext | Gemeinsamer Text fuer Embedding, Reranking und Antwortgenerierung |
| vector | Vektor des chunktext, mit Modell, Dimension und Normalisierungsangabe |

Bei Keyword-Anreicherung setzt sich `chunktext` aus Keywords, einem Zeilenumbruch und `source_text` zusammen. Ohne Anreicherung entspricht `chunktext` dem `source_text`. Die Pipeline speichert den eingebetteten Text unverändert in `chunktext`. Reranker und Antwortmodell verwenden denselben Text.

Die Pipeline schreibt versionierte Artefakte `chunks.json` und `enriched.json`. Sie enthalten Quellpfad, SHA-256 der Quelldatei, Stufe, Strategieparameter und geordnete Ergebnisse. Die berechneten Vektoren gehen direkt an die Vector-API. Enriched-Artefakte speichern pro Chunk die Anfragezeit und verfuegbare Ollama-Zeit- und Tokenmetriken.

Ein Chunkingartefakt koennte gekuerzt so aussehen:

```json
{
  "format_version": 1,
  "stage": "chunks",
  "document_id": "pg3060",
  "source": "<absoluter Quellpfad>",
  "source_version": "<Inhaltsdigest der Quelldatei>",
  "chunking": {
    "strategy": "recursive",
    "parameters": {"size": 1000, "overlap": 150}
  },
  "chunks": [
    {"chunk_id": "pg3060-1", "source_text": "Erster Textabschnitt ..."},
    {"chunk_id": "pg3060-2", "source_text": "Zweiter Textabschnitt ..."}
  ]
}
```

Wiederverwendung ist explizit: Der Anwender waehlt ein gespeichertes Eingabeartefakt. Kein automatischer globaler Cache ist erforderlich. Der Ablauf prueft Dateiformat und benoetigte Felder; die Verwendung einer vorhandenen Anreicherung behauptet nicht, das Modell erneut ausgefuehrt zu haben. Neue Laufzeiten werden von gespeicherten Herkunftsmetriken getrennt. Artefakte werden erst nach vollstaendigem Schreiben als verwendbar markiert; abgebrochene Dateien sind keine erfolgreichen Zwischenergebnisse.

## 8.4.6 CLI

Die folgenden Befehle werden aus dem Projektstamm ausgefuehrt. Jeder Pipeline-Aufruf erfordert ein neues Ausgabeverzeichnis.

```powershell
# Nur Chunking
python -m Ingest.chunk --file Ingest/pg3060.txt `
  --config Ingest/experiments/test-recursive-1000.json `
  --output artifacts/test-recursive-1000/chunks.json

# Vollstaendiger Import mit derselben Versuchskonfiguration
python -m Ingest.pipeline --file Ingest/pg3060.txt `
  --config Ingest/experiments/test-recursive-1000.json `
  --output-dir artifacts/test-recursive-1000/run-001

# Ab vorhandenen Chunks: Anreicherung, Embedding und Schreiben
python -m Ingest.pipeline --from chunks `
  --input artifacts/test-recursive-1000/chunks.json `
  --config Ingest/experiments/test-recursive-1000.json `
  --output-dir artifacts/test-recursive-1000/run-002
```

Der reine Anreicherungsaufruf `python -m Ingest.enrich --input <chunks.json> --config <Versuch.json> --output <enriched.json>` endet nach dem Schreiben des Artefakts. Modell, eingebaute Promptversion oder ein eigener versionierter Systemprompt werden in `enrichment.parameters` gewaehlt. Beispiele stehen in der [Importanleitung](../Ingest/README.md).

Der reine Chunkingaufruf benoetigt nur den chunking-Abschnitt der Konfiguration und keinen Datenbank- oder Modellzugriff. Mit `--from enriched --input <Pfad zu enriched.json>` beginnt der Ablauf beim Embedding. Die Chunkingparameter und bei Anreicherungsartefakten auch die Anreicherungsparameter muessen uebereinstimmen. Fuer ein anderes Embedding werden das Modell und die manuell zugeordnete Set-ID angepasst. Nach einem Abbruch zeigt die Pipeline den Startpunkt für den nächsten Aufruf an.

## 8.4.7 Identitaet, Wiederholung und Abschluss

Die Dokumentidentitaet wird durch den Dateinamen ohne die letzte Erweiterung bestimmt, in Python durch `Path(file_path).stem`. Der Dateistamm muss innerhalb eines embedding_set_id eindeutig sein, auch ueber verschiedene Quellverzeichnisse hinweg. Die Chunk-ID lautet `<Dateistamm>-<Chunknummer>`; die Nummerierung beginnt bei 1. Beispiel: rom.band1.txt ergibt rom.band1-1, rom.band2.txt ergibt rom.band2-1. Eine Datei ohne Erweiterung behaelt ihren Namen; bei rom.tar.gz wird nur .gz entfernt.

Chunker liefern Reihenfolge und Text. Der gemeinsame Ablauf vergibt daraus die IDs aus Dateistamm und Chunknummer. Der Inhaltsdigest hält die Quellversion in den Artefakten fest. Unveränderte Wiederholungen verwenden dieselben Schlüssel.

Gleiche Staemme wie rom.txt und rom.md fuehren innerhalb desselben Sets zu denselben Chunk-IDs. Dasselbe gilt fuer gleichnamige Dateien aus verschiedenen Verzeichnissen. Diese Faelle werden durch manuelle Namenswahl oder getrennte Sets vermieden; eine zusätzliche technische Kollisionsabsicherung ist nicht vorgesehen. Das bewusst akzeptierte Restrisiko ist in [R-02](11-1-risiken.md#r-02-dateistamm-als-dokumentidentitaet) festgehalten.

Der Import migriert oder entfernt keine alten Schlüssel, die aus der früheren Erste-Punkt-Regel stammen. Vor einem Wiederholungsimport sind betroffene Bestandsdaten zu prüfen und ihre Bereinigung zu planen.

`Ingest.pipeline` reichert Chunks einzeln an, berechnet ihr Embedding und schreibt sie per `POST /vectors`. Bestätigte Chunks sind sofort abrufbar. Nach einem Abbruch kann der Datenstand neue, alte und überzählige Chunks enthalten. Dieser Zwischenstand ist im Sinne von Eventual Consistency akzeptiert. [Risiko R-03](11-1-risiken.md#r-03--vorübergehend-inkonsistenter-chunkbestand-bei-importabbrüchen), [Architekturentscheidung 9.3](9-architekturentscheidungen.md#93-eventual-consistency-beim-dokumentimport)

Nach dem letzten erfolgreichen Write entfernt `DELETE /chunks` mit `from` gleich Gesamtzahl plus eins überzählige kanonische IDs desselben Dateistamms und Sets. Die Grenze ist die Gesamtzahl der Chunks des aktuellen Inputs, unabhängig vom Startpunkt. Die Aufrufer koordinieren Läufe für dasselbe Dokument und Set.

Bei früheren Erste-Punkt-IDs kann beispielsweise `rom-1` zu `rom.band1.txt`, `rom.txt` oder einer anderen Quelle gehören. Sichere den Altbestand und prüfe die Zuordnung anhand von Importprotokollen und Inhalten. Prüfe nach dem Neuimport die erwarteten IDs und lösche eindeutig zugeordnete alte IDs per `DELETE /chunks` mit dem alten Dateistamm als `document_id`, dem Set als `embedding_set_id` und der alten Chunknummer in `from` und `to`. Bei unklarer Zuordnung verwende ein separates Set und bewahre den Altbestand auf.

## 8.4.8 Fehler, Wiederaufnahme und Metriken

Die Pipeline gibt beim Abbruch die nächste unbestätigte Chunknummer und das passende `--start` aus und weist auf ein neues Ziel für `--output-dir` hin. Ein bereits vorhandenes Ziel meldet die Pipeline vor dem ersten Dienstaufruf. Mit derselben Eingabe, Konfiguration und API-Adresse lässt sich der Import an der ausgegebenen Chunknummer fortsetzen. Bei einer verlorenen Speicherantwort schreibt der nächste Lauf diesen Chunk erneut. Bei einem Bereinigungsfehler führt die ausgegebene Nummer ausschließlich zur Bereinigung. `--start` kann auch nach einem erfolgreichen Import einen bestehenden Präfix überspringen. Die [Importanleitung](../Ingest/README.md) zeigt Aufrufe und Exitcodes.

Der Import bricht beim ersten Fehler ab und gibt Fehlerphase, Chunknummer und Fehlerklasse aus. Bei fehlgeschlagenen HTTP-Aufrufen ergänzt er die Request-ID. Bei einer Fehlerantwort meldet er auch den HTTP-Status und den verfügbaren Problemtyp. Fehlerlogs geben keine Providerantworten aus. [Zeitlimits und Wiederholungsregeln](8-3-error-handling.md#834-timeouts-und-wiederholungen)

Anreicherungsartefakte enthalten die gemessenen Anfragedauern sowie verfügbare Provider-Ladezeiten und Tokenzahlen. Anzahl und Größen der Chunks, Overlapparameter und Umfang der Anreicherung sind Versuchsdaten.

<a id="849-einfuehrung-und-abnahme"></a>

## 8.4.9 Abnahmekriterien

Neue Strategien setzen einen konkreten Versuch voraus. Bei der Ablösung eines Importeinstiegs ist zu prüfen, ob der unterstützte Einstieg dessen vorgesehene Verwendung abdeckt. Abgelöste Einstiege werden archiviert oder eindeutig gekennzeichnet.

Abnahme gemaess Kapitel 8.1: deterministische Tests fuer Parameter, Grenzen, Overlap, Reihenfolge, Identitaet und Artefaktruecklesen; Schnittstellentests fuer Textbildung und das Ueberspringen bereits ausgefuehrter Stufen; isolierte Integration fuer Keyword-/Embeddingprovider und Speicherung. Namenskollisionen, verkuerzte Neuimporte, Teilimporte und Resume benoetigen eigene Tests. Bei Qualitaetsvergleichen werden moeglichst einzelne Faktoren geaendert; ein anderer Chunker mit gleichzeitig anderer Anreicherung ist kein isolierter Chunkingvergleich.
