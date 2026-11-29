<!--

purpose: "Gründe und Konsequenzen wesentlicher Architekturentscheidungen nachvollziehbar festhalten."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Nur weitreichende, schwer umkehrbare, riskante oder strittige Entscheidungen aufnehmen. Lokale Entscheidungen beim zuständigen Baustein oder Konzept dokumentieren."
  - "Je Entscheidung möglichst Datum und Status, Kontext und Kriterien, erwogene Alternativen, Entscheidung und wesentliche Konsequenzen erfassen. Fehlende Informationen als unbekannt kennzeichnen. Abgelöste Entscheidungen als solche markieren und mit der Nachfolgeentscheidung verknüpfen."
  - "Entscheidungsstatus und Entscheidungsdatum beim jeweiligen Eintrag führen. Konkrete Schnittstellenvorgaben, Abläufe und Bereitstellung in den zuständigen Sichten pflegen. Umsetzungsberichte sowie Änderungs-, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md dokumentieren."

-->

# 9 Architekturentscheidungen

## 9.1 Modell und Embedding-Set trennen (21.11.2026, TS-01)

**Status** · entschieden

`embedding_set_id` kennzeichnet Vektoren aus einer gemeinsamen Verarbeitungsvariante. Die Kennung ist unabhängig vom Modellnamen und vom einzelnen Ausführungslauf. Dadurch können Wiederholungsimporte dasselbe Set nutzen und unterschiedliche Verarbeitungsvarianten mit demselben Modell getrennt ausgewertet werden.

Modell und Set müssen unabhängig konfigurierbar sein. Die APIs verwenden `embedding_set_id`, die CLI verwendet `--embedding-set-id`. Nur die Zeilenzählung kann ohne Set-ID alle Sets umfassen. Die RAG-API verwendet ohne Angabe das konfigurierte Standard-Set. Die Parameterzuordnung erfolgt gemäß Abschnitt 9.3.

## 9.2 Chunktext explizit benennen (21.11.2026)

**Status** · entschieden

Der zur Kontextbildung verwendete Text trägt durchgängig den Namen `chunktext`, damit SQL, Vector-API, Import, Retrieval, Reranking und Analyse dasselbe Feld eindeutig benennen. `/find` durchsucht dieses Feld mit `ILIKE`. Die Entscheidung sieht keinen Kompatibilitätsalias vor und erfordert deshalb eine koordinierte Anpassung externer API-Clients.

## 9.3 Set-Konfiguration manuell dokumentieren (21.11.2026)

**Status** · entschieden

Die Zuordnung von Verarbeitungsparametern zu `embedding_set_id` wird ausschließlich im [Set-ID-Verzeichnis, Abschnitt 8.2](8-2-embedding-sets.md) gepflegt. Die Entscheidung ersetzt den Vorschlag aus TS-04 zur technischen Absicherung der Set-Zuordnung. Sie sieht keine zusätzliche technische Speicherung, Konfigurationsprüfung oder automatische Vergabe von Set-Identitäten vor.

Vor neuen Imports werden Set-ID und tatsächliche Parameter manuell dokumentiert; bei geänderter Verarbeitung wird eine neue Kennung gewählt. Historisch unbekannte Angaben bleiben als unbekannt gekennzeichnet. Vorhandene Daten bleiben erhalten. Die Möglichkeit einer versehentlichen Vermischung oder Überschreibung bei falsch gewählter Kennung wird als [Risiko R-01](11-1-risiken.md#r-01--manuelle-zuordnung-von-importvarianten--akzeptiertes-risiko) bewusst akzeptiert. Die Dokumentation verhindert solche Fehler nicht technisch.

## 9.4 Eventual Consistency beim Dokumentimport (25.11.2026)

**Status** · entschieden

Der Import schreibt Chunks einzeln und macht bestätigte Chunks sofort abrufbar. Nach einem Abbruch bleiben diese Chunks erhalten. Der vorgesehene Datenstand wird erst mit dem erfolgreichen Abschluss einschließlich Bereinigung erreicht. Wiederaufnahme und Bereinigung sind im [Importkonzept](8-4-importkonzept.md#847-identitaet-wiederholung-und-abschluss) festgelegt.

Eine automatische Sicherung der bisherigen Chunks vor jedem Wiederholungsimport ist fachlich nicht erforderlich. Für die Importversuche zählt der vollständig verarbeitete Zielstand. Der vorherige Stand lässt sich bei Bedarf aus der ursprünglichen Eingabe mit der zugehörigen Konfiguration erneut importieren. Automatische Sicherungen würden bei den häufigen Wiederholungen zusätzliche Lese- und Schreibvorgänge verursachen und die Laufzeit aus Projektsicht zu stark erhöhen. Der vorübergehend gemischte Datenstand wird daher bewusst akzeptiert. [Risiko R-03](11-1-risiken.md#r-03--vorübergehend-inkonsistenter-chunkbestand-bei-importabbrüchen)

## 9.5 Herkunft und Reihenfolge in der Chunk-ID abbilden (27.11.2026, TS-23)

**Status** · entschieden

Bei der Auswertung muss jederzeit direkt an der Chunk-ID erkennbar sein, aus welchem Dokument ein Treffer stammt und wo er ungefähr im Dokument liegt. Die ID behält deshalb das Format `<Dateistamm>-<Chunknummer>`. Der Dateistamm bezeichnet den Dateinamen ohne die letzte Erweiterung. Die bei 1 beginnende Chunknummer gibt die Reihenfolge im Dokument für den jeweiligen Import an. Beispielsweise bezeichnet `rom.band1-17` den 17. Chunk aus `rom.band1.txt`. [Importkonzept 8.4](8-4-importkonzept.md#847-identitaet-wiederholung-und-abschluss)

Eine künstliche ID mit separat gespeicherter Dokumentkennung und Chunknummer wurde erwogen. Für diese Anwendung müssten viele Abfragen und Reports dann zusätzliche Felder abrufen und ausgeben, um die Herkunft und ungefähre Position eines Treffers sichtbar zu machen.

Import und Löschabfrage verwenden das Format gemeinsam. Eine spätere Formatänderung muss deshalb beide Bausteine und bestehende IDs berücksichtigen. Der Dateistamm muss innerhalb eines Embedding-Sets eindeutig sein. [TS-23](11-2-technische-schulden.md#ts-23--dokumentzugehörigkeit-an-das-format-der-chunk-id-gekoppelt) · [Risiko R-02](11-1-risiken.md#r-02-dateistamm-als-dokumentidentitaet)

## 9.6 RAG-Orchestrierung als einziger CLI-Verarbeitungspfad (TS-09)

**Status** · entschieden

Die RAG-API ist der gemeinsame Verarbeitungspfad, damit CLI und HTTP-Aufrufer dieselbe fachliche Verarbeitung nutzen. `interact.py` delegiert an `/process` und bleibt für Argumentprüfung, Darstellung und Dateiexport zuständig. `analyze.py` delegiert Retrieval, Distanzdiagnostik und Generierung an die Evaluationsendpunkte derselben API.

Reranking und Modellwahl sind explizite API-Optionen. Ohne Reranking-Option bleibt Reranking für `/process` deaktiviert. Ursprüngliche und ausgewählte Treffer stehen in getrennten Antwortfeldern. Antwortmodell und weitere Schnittstellenvorgaben sind in der [Bausteinsicht](5-bausteinsicht.md#532-rag-api) festgelegt. Der synchrone Aufruf bietet kein Fortschrittsstreaming. Bei späteren Providerfehlern entfällt der CLI-Export.

## 9.7 Stateless Evaluationsendpunkte

**Status** · entschieden

Die drei `/evaluate`-Endpunkte sind zustandslose RAG-HTTP-Adapter. Einheitliche Chunkobjekte erhalten Identität, Distanzen und Scores über die Schritte hinweg. `next_request` übergibt Frage, Ergebnisse und Folgeparameter explizit, damit gespeicherte Zwischenergebnisse für getrennte Versuchsreihen ausreichen. Die Adapter verwenden gemeinsame Providerfunktionen, um einen zweiten fachlichen Verarbeitungskern zu vermeiden. Die frühere SQL- und LangChain-Orchestrierung war eine verworfene Alternative.

## 9.8 Lokale Referenzumgebung

**Status** · entschieden. Entscheidungsdatum, Auswahlgründe und erwogene Alternativen sind nicht dokumentiert.

Windows mit PowerShell ist die dokumentierte Referenz für Einrichtung und Start. Podman betreibt die lokalen Container und die isolierten Integrationsumgebungen. Ollama stellt die lokalen Modelle bereit und läuft in der Referenzumgebung außerhalb der Container. Für weitere Plattformen sind der Betrieb gesondert nachzuweisen und die Startanleitungen anzupassen. [Randbedingungen](2-randbedingungen.md) · [Verteilungssicht](7-verteilungssicht.md)

## 9.9 PostgreSQL mit pgvector als Vektorspeicher

**Status** · entschieden. Entscheidungsdatum, Auswahlgründe und erwogene Alternativen sind nicht dokumentiert.

PostgreSQL mit pgvector ist der Vektorspeicher für Chunktexte, Set-Kennungen und Embeddings. Die Wahl bindet Speicherung und Ähnlichkeitssuche an den Vektortyp, die Distanzoperatoren und die Indizes von pgvector. Bei einem Wechsel der Speichertechnologie sind bestehende Daten zu erhalten und die Suchsemantik zu berücksichtigen. [Regeln für Speicherung und Suche](5-bausteinsicht.md#regeln-für-speicherung-und-suche)
