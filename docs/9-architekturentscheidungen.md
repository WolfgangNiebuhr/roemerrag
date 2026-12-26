<!--

purpose: "Gründe und Konsequenzen wesentlicher Architekturentscheidungen nachvollziehbar festhalten."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Nur weitreichende, schwer umkehrbare, riskante oder strittige Entscheidungen aufnehmen. Lokale Entscheidungen beim zuständigen Baustein oder Konzept dokumentieren."
  - "Jede Entscheidung erhält eine Markdown-Überschrift zweiter Ebene im Format `## 9.<laufende Nummer> <Titel der Architekturentscheidung>`. Bestehende Entscheidungsnummern beibehalten."
  - "Je Entscheidung genau diese fünf Markdown-Überschriften dritter Ebene in dieser Reihenfolge verwenden: Status, Kontext, Optionen, Entscheidung, Konsequenzen."
  - "Status: vorgeschlagen, angenommen, abgelehnt, veraltet oder durch eine andere Entscheidung ersetzt. Das belegte Entscheidungsdatum hier angeben. Ist nur die erste Dokumentation oder Nutzung datierbar, diese ausdrücklich so benennen. Ersetzte Entscheidungen mit der Nachfolgeentscheidung verknüpfen."
  - "Kontext: Anlass, Problemstellung, Anforderungen und relevante Rahmenbedingungen beschreiben."
  - "Optionen: Die gewählte Lösung und die belegten erwogenen Alternativen mit ihren jeweiligen Vor- und Nachteilen beschreiben. Frühere Umsetzungen und Entwürfe als solche kennzeichnen. Heutige Abwägungen hier aufnehmen und ausdrücklich als heutige Bewertung kennzeichnen."
  - "Entscheidung: Ausschließlich die dauerhafte Festlegung und ihre belegte Begründung festhalten."
  - "Konsequenzen: Wesentliche Vorteile, Nachteile, Risiken, Einschränkungen und Folgeaufwände beschreiben. Historische Umstellungsfolgen als solche kennzeichnen."
  - "Historische Angaben anhand der Git-Historie und des Changelogs prüfen. Fehlende Informationen als unbekannt kennzeichnen. Bei Bedarf auf die Belege verweisen."
  - "Konkrete Schnittstellenvorgaben, Abläufe und Bereitstellung in den zuständigen Sichten pflegen. Umsetzungsberichte sowie Änderungs-, Prüf- und Ausrollnachweise ausschließlich in ../changelog.md dokumentieren."

-->

# 9 Architekturentscheidungen

## 9.1 Set-ID unabhängig von Embeddingmodell und Importlauf vergeben

### Status

Angenommen am 21.11.2026.

### Kontext

Für Vergleichsversuche müssen unterschiedliche Verarbeitungsvarianten mit demselben Embeddingmodell getrennt abrufbar sein. Zugleich soll ein Wiederholungsimport mit unveränderter Verarbeitung denselben Bestand aktualisieren können.

Getrennte Set-IDs setzen die Strategie zur Trennung von Verarbeitungsvarianten um. [Lösungsstrategie Erweiterbarkeit](4-loesungsstrategie.md#erweiterbarkeit)

### Optionen

Eine eigenständige Set-ID bleibt über Wiederholungsimporte hinweg verwendbar und erfordert eine separate Zuordnung zu den Verarbeitungsparametern.

### Entscheidung

Das Embeddingmodell berechnet die Vektoren, die `embedding_set_id` kennzeichnet den Bestand einer Verarbeitungsvariante, und ein Importlauf bezeichnet einen einzelnen Verarbeitungsvorgang. Modell und Set sind unabhängig konfigurierbar.

### Konsequenzen

Chunk-ID und Set-ID bilden gemeinsam den Speicherschlüssel. Dieselbe Chunk-ID kann in mehreren Sets vorkommen. Einzelabruf und Suche sind jeweils auf ein Set beschränkt. Das für die Suche verwendete Embeddingmodell muss zur Verarbeitung des gewählten Sets passen. Das Verfahren zur Zuordnung beschreibt [Entscheidung 9.2](#92-set-konfiguration-manuell-dokumentieren).

## 9.2 Set-Konfiguration manuell dokumentieren

### Status

Angenommen am 21.11.2026.

### Kontext

Für reproduzierbare Vergleiche muss nachvollziehbar sein, mit welchen Parametern die Chunks und Vektoren eines Sets erzeugt wurden. Aus der frei vergebenen Set-ID lassen sich diese Parameter allein nicht ableiten.

Die dokumentierte Zuordnung macht getrennte Verarbeitungsvarianten für spätere Vergleiche nachvollziehbar. [Lösungsstrategie Erweiterbarkeit](4-loesungsstrategie.md#erweiterbarkeit)

### Optionen

- Die Zuordnung manuell dokumentieren. Das spart zusätzliche Speicherung und Prüfmechanismen, erfordert aber sorgfältige Pflege.
- Die Konfiguration technisch speichern und Änderungen über neue Identitäten abbilden. Das macht Varianten technisch unterscheidbar und erfordert zusätzliche Speicherung und Zuordnungslogik.

### Entscheidung

Vor dem Import werden die Set-ID und die tatsächlich verwendeten Verarbeitungsparameter ausschließlich im Set-ID-Verzeichnis manuell zugeordnet. Geänderte Verarbeitung erhält eine neue Set-ID. Suchmetrik, Trefferzahl, Reranker und Antwortmodell gehören zum jeweiligen Evaluationsversuch. [Set-ID-Verzeichnis](8-2-embedding-sets.md)

### Konsequenzen

Evaluationen nennen die verwendete Set-ID. Unbekannte Parameter bleiben als solche gekennzeichnet. Eine falsche Zuordnung kann Vergleiche schwer reproduzierbar machen, Varianten vermischen oder Chunks überschreiben. Dieses Risiko wird akzeptiert. [Risiko R-01](11-1-risiken.md#r-01--manuelle-zuordnung-von-importvarianten--akzeptiertes-risiko)

## 9.3 Eventual Consistency beim Dokumentimport

### Status

Angenommen am 25.11.2026.

### Kontext

Ein Wiederholungsimport soll den Chunkbestand eines Dokuments im gewählten Set vollständig aktualisieren. Liefert er weniger Chunks, müssen die überzähligen alten Chunks entfernt werden. Bei einem Abbruch soll sich der Import fortsetzen lassen, ohne bereits bestätigte Chunks erneut zu verarbeiten.

Die Wiederaufnahme nutzt bereits bestätigte Importergebnisse und spart die erneute Verarbeitung dieser Chunks. [Lösungsstrategie Kosteneffizienz](4-loesungsstrategie.md#kosteneffizienz)

### Optionen

- Einzelwrites mit abschließender Bereinigung machen bestätigte Chunks sofort abrufbar. Nach einem Abbruch kann der Bestand vorübergehend gemischt sein.
- Eine atomare Freigabe hält den bisherigen vollständigen Bestand bis zur Freigabe abrufbar und erfordert Unterstützung im Datenbankschema.
- Einzelwrites um eine automatische Sicherung ergänzen. Das ermöglicht die Wiederherstellung des vorherigen Bestands und verlängert den Import durch zusätzliche Lese- und Schreibvorgänge.

### Entscheidung

Der Import schreibt Chunks einzeln und entfernt nach Bestätigung aller Schreibvorgänge überzählige Chunks desselben Dokuments im selben Set. Mit der Bereinigung ist der Import abgeschlossen. Vorübergehend gemischte Bestände werden akzeptiert. Eine automatische Sicherung pro Wiederholungsimport entfällt, da sich der vorherige Stand bei Bedarf aus der ursprünglichen Eingabe und Konfiguration erneut importieren lässt.

### Konsequenzen

Nach einem Abbruch bleiben bestätigte Chunks erhalten. Mit derselben Eingabe, Konfiguration und Set-ID lässt sich der Import an der gemeldeten Chunknummer fortsetzen oder die Bereinigung separat nachholen. Vergleichsmessungen für den betroffenen Bestand erfolgen erst nach erfolgreichem Abschluss. [Importkonzept](8-4-importkonzept.md#847-identitaet-wiederholung-und-abschluss) · [Risiko R-03](11-1-risiken.md#r-03--vorübergehend-inkonsistenter-chunkbestand-bei-importabbrüchen)

## 9.4 Herkunft und Reihenfolge in der Chunk-ID abbilden

### Status

Angenommen am 27.11.2026.

### Kontext

Bei der Auswertung von Treffern müssen das Ursprungsdokument und die ungefähre Position darin direkt aus der Chunk-ID erkennbar sein.

Dateistamm und Chunknummer machen Herkunft und Reihenfolge bei der Prüfung von Suchtreffern nachvollziehbar. Das unterstützt das Qualitätsziel Testbarkeit. [Qualitätsziele in Kapitel 1.2](1-einfuehrung-und-ziele.md#12-qualitätsziele)

### Optionen

- Dateistamm und Chunknummer in der ID führen. Abfragen und Berichte können daraus Herkunft und Reihenfolge ablesen. Import und Löschabfrage sind an das Format gebunden.
- Eine künstliche ID verwenden und Dokumentkennung sowie Chunknummer separat speichern. Die Löschabfrage kann dann die separaten Felder verwenden. Abfragen und Berichte müssen diese zusätzlich abrufen und anzeigen.

### Entscheidung

Die Chunk-ID hat das Format `<Dateistamm>-<Chunknummer>`. Der Dateistamm ist der Dateiname ohne die letzte Erweiterung. Die Nummer gibt die Reihenfolge im Import an und beginnt bei 1. So bezeichnet `rom.band1-17` den 17. Chunk aus `rom.band1.txt`. [Importkonzept](8-4-importkonzept.md#847-identitaet-wiederholung-und-abschluss)

### Konsequenzen

Der Dateistamm muss innerhalb eines Embedding-Sets eindeutig sein. Dateien mit demselben Stamm können im selben Set Chunks gegenseitig überschreiben oder gemischte Restbestände hinterlassen. Kollidierende Quellen werden umbenannt oder getrennten Sets zugeordnet. [Risiko R-02](11-1-risiken.md#r-02-dateistamm-als-dokumentidentitaet)

Wiederholungsimporte können dieselben Chunk-IDs verwenden. Eine Formatänderung muss den Import, die Löschabfrage und bestehende IDs berücksichtigen.

## 9.5 RAG-Orchestrierung als einziger CLI-Verarbeitungspfad

### Status

Angenommen. Erstmals dokumentiert am 22.11.2026.

### Kontext

RAG-Versuche über CLI und HTTP müssen bei gleicher wirksamer Konfiguration fachlich vergleichbar sein. Abweichende Standardwerte oder Verarbeitungsregeln würden den Einfluss einzelner Versuchsparameter verschleiern.

Die gemeinsame Orchestrierung bündelt Änderungen an Verarbeitungsschritten für CLI- und HTTP-Aufrufer an derselben Stelle. [Lösungsstrategie Erweiterbarkeit](4-loesungsstrategie.md#erweiterbarkeit)

### Optionen

- Getrennte Verarbeitungspfade ermöglichen unabhängige Abläufe und erfordern die Pflege gemeinsamer Regeln an mehreren Stellen.
- Gemeinsame Funktionen und Konfigurationsobjekte vereinheitlichen einzelne Schritte. Die Aufrufwege müssen den Ablauf weiterhin selbst koordinieren.
- Die gemeinsame Orchestrierung über die RAG-API bündelt Ablauf und Standardwerte. Die CLI benötigt dafür eine erreichbare RAG-API.

### Entscheidung

Die RAG-API orchestriert Embedding, Retrieval, optionales Reranking und Generierung für alle Aufrufer. `interact.py` nutzt `/process`, `analyze.py` die Evaluationsendpunkte aus [Entscheidung 9.6](#96-zustandslose-evaluationsendpunkte). Versuchsparameter werden explizit übergeben.

### Konsequenzen

`interact.py` prüft Argumente, stellt Ergebnisse dar und exportiert sie. Änderungen an der fachlichen Verarbeitung gelten für alle Aufrufer der RAG-API. Der synchrone CLI-Aufruf bietet kein Fortschrittsstreaming. Bei einem Providerfehler während der Verarbeitung entfällt der Export. [Bausteinsicht](5-3-2-rag-api.md#532-rag-api)

## 9.6 Zustandslose Evaluationsendpunkte

### Status

Angenommen. Erstmals dokumentiert am 22.11.2026.

### Kontext

Retrieval, Reranking und Generierung müssen sich einzeln untersuchen und messen lassen. Experimente sollen denselben Schritt mit gespeicherten Zwischenergebnissen wiederholen können, um den Einfluss einzelner Parameter zu beurteilen.

Die getrennten Endpunkte machen einzelne Verarbeitungsschritte mit kontrollierten Eingaben prüfbar und erlauben Versuche mit gespeicherten Zwischenergebnissen. [Lösungsstrategie Testbarkeit](4-loesungsstrategie.md#testbarkeit) · [Lösungsstrategie Erweiterbarkeit](4-loesungsstrategie.md#erweiterbarkeit)

### Optionen

- Die gesamte RAG-Pipeline pro Versuch ausführen. Das eignet sich für Ende-zu-Ende-Messungen. Bei Messungen einzelner Schritte kosten die übrigen Schritte zusätzliche Laufzeit und können bei tokenbasierter Abrechnung zusätzliche Kosten verursachen.
- Zustandslose Endpunkte für einzelne Schritte bieten isolierte Messungen ohne erneute Ausführung der übrigen Schritte.

### Entscheidung

Retrieval, Reranking und Generierung sind über eigene zustandslose Evaluationsendpunkte aufrufbar. Sie nutzen die gemeinsame RAG-Verarbeitung. Jede Anfrage enthält die Eingaben für ihren Schritt, sodass der Server keinen Sitzungszustand speichern muss. Die Antwort enthält das Ergebnis des Schritts. Aufrufer bestimmen die Eingabestruktur und Optionen der Folgeanfragen.

### Konsequenzen

Aufrufer steuern die Abfolge und verwalten die Eingaben und Zwischenergebnisse für Wiederholungen. Einheitliche Chunkobjekte erhalten dabei die Chunk-ID, Distanzen und vorhandene Scores. Neue Optionen eines Schritts können in `evaluate` und am betreffenden Endpunkt eingeführt werden.

## 9.7 Lokale Referenzumgebung

### Status

Angenommen.

### Kontext

Einrichtung, Betrieb und isolierte Integrationstests brauchen einen einheitlichen lokalen Referenzaufbau. Dazu gehören die Ausführung der Projektcontainer und ein erreichbarer Modelldienst für Embedding und Textgenerierung. Windows ist als Host vorgegeben. [Technische Randbedingungen in Kapitel 2](2-randbedingungen.md#21-technische-randbedingungen)

Die Referenzumgebung bündelt plattformabhängige Einrichtung und Dienstanbindung in der Bereitstellung. [Betrieb auf weiteren Plattformen](4-loesungsstrategie.md#betrieb-auf-weiteren-plattformen)

### Optionen

**Container-Laufzeit**

| Option | Vorteile | Nachteile |
|---|---|---|
| Podman mit WSL2 (gewählt) | Startanleitung und isolierte Integrationstests sind auf diese Container-Laufzeit abgestimmt. | Eine Podman-Machine ist erforderlich. Der Zugriff auf Host-Ollama muss über die Windows-/WSL-Grenze eingerichtet werden. [Verteilungssicht](7-verteilungssicht.md) |
| Docker Desktop mit WSL2 und Compose | Compose beschreibt Dienste, Netze und Volumes gemeinsam. Host-Ollama ist aus Containern über `host.docker.internal` adressierbar. | Ein üblicher Compose-Aufbau verwendet Dienstnamen für interne Aufrufe. Der gemeinsame Pod, die Start- und Testabläufe sowie Portbindungen und der Umgang mit Bestandsvolumes müssten angepasst werden. [Compose-Netzwerk](https://docs.docker.com/compose/how-tos/networking) · [Docker Desktop-Hostzugriff](https://docs.docker.com/desktop/features/networking/networking-how-tos/) |
| Docker Engine mit Compose in einer eigenen WSL2-Distribution | Linux-naher Containerbetrieb ohne Docker Desktop. Dienste, Netze und Volumes lassen sich in Compose beschreiben. | Distribution und Engine müssen eigenständig gepflegt werden. Zusätzlich zur Compose-Umstellung wären Windows-Portfreigaben und der Zugriff auf Host-Ollama zu prüfen. [Docker Engine](https://docs.docker.com/engine/install/) · [WSL-Integration](https://learn.microsoft.com/en-us/windows/dev-environment/wsl-interop) |

Podman dokumentiert WSL2 für alle Windows-Editionen einschließlich Home, sofern die Systemvoraussetzungen erfüllt sind. Docker Desktop nennt Home für Linux-Container, führt Home in der WSL2-Systemanforderungsliste jedoch nicht ausdrücklich auf. Für Windows-Container verlangt Docker Desktop Pro oder Enterprise. Römer-RAG benötigt Linux-Container. [Podman-Voraussetzungen](https://podman-desktop.io/docs/installation/windows-install) · [Docker Desktop-Voraussetzungen](https://docs.docker.com/desktop/setup/install/windows-install/) · [Microsoft WSL-FAQ](https://learn.microsoft.com/en-us/windows/wsl/faq)

Für dieses Projekt wiegen die erprobten Betriebs- und Testabläufe mit Podman schwerer als der Gewinn durch eine deklarative Compose-Konfiguration.

**Start- und Betriebsautomation**

Die Automation umfasst Einrichtung, Start und Statusprüfungen ebenso wie Dateiimporte und reproduzierbare Experimente. Bewertet wird der Aufwand, vom interaktiven Einzelaufruf zu einem Skript zu gelangen, das mehrere Dateien oder Parameter verarbeitet, Ergebnisse ablegt und auf Fehler reagiert.

| Option | Vorteile | Nachteile |
|---|---|---|
| PowerShell auf Windows (gewählt) | Geringer Aufwand für interaktive Aufrufe, Windows-Dateien und Host-Dienste. Schleifen, Objekt-Pipelines und HTTP-/JSON-Funktionen halten Skripte für Dateiimporte, Versuchsreihen und Ergebnisexport kompakt. | Bei Aufrufen externer Programme erfordern Argumentübergabe und Fehlerprüfung besondere Aufmerksamkeit. Bedingte Ketten mit `&&` setzen PowerShell 7 voraus. [PowerShell-Pipelines](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pipelines) · [Bedingte Befehlsketten](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pipeline_chain_operators) |
| Windows-CMD (`cmd.exe`) | Geringer Aufwand für Einzelaufrufe und kurze Ketten mit Umleitung oder `&&`. Windows-Programme und Dateien sind direkt erreichbar. | Batch-Schleifen, Variablenexpansion, Quoting und Fehlerbehandlung werden bei mehreren Dateien oder Parameterkombinationen aufwendiger. Strukturierte Ergebnisse wie JSON erfordern typischerweise zusätzliche Werkzeuge. |
| Bash in WSL2 | Kurze Befehlsfolgen, Text-Pipelines und Schleifen über Dateien oder Parameter lassen sich kompakt schreiben. Linux-Werkzeuge eignen sich für die Verarbeitung von Versuchsergebnissen. | Windows-Pfade, Host-Dienste und Aufrufe von Windows-Programmen erfordern an der WSL-Grenze zusätzliche Arbeit. Für strukturierte Daten braucht Bash üblicherweise Werkzeuge wie `jq`. [WSL-Integration](https://learn.microsoft.com/en-us/windows/dev-environment/wsl-interop) |
| Python | Für wiederholbare Import- und Versuchsreihen lassen sich Dateizugriffe, Parameterkombinationen, JSON/CSV, Protokollierung und Fehlerbehandlung strukturiert umsetzen und testen. | Für kurze ad-hoc-Befehlsfolgen ist der Aufwand höher. Ein Skript muss externe Prozesse, Argumente, Ausgaben und Fehler explizit behandeln. Windows-spezifische Betriebsaufrufe bleiben erforderlich. |

Für die Mischung aus interaktiven Aufrufen, Dateiimporten und automatisierten Versuchsreihen bietet PowerShell auf dem Windows-Host den geringsten Zusatzaufwand.

**Modelldienst**

Der lokale Modelldienst muss Embeddings für Import und Suche sowie Text für Anreicherung und Antwortgenerierung liefern. Für Versuchsreihen müssen sich die verwendeten Modelle gezielt auswählen lassen.

| Option | Vorteile | Nachteile |
|---|---|---|
| Ollama auf Windows (gewählt) | Native Windows-Installation mit Modellverwaltung und HTTP-API für Embeddings, Chat und Textgenerierung. Eine lokale Instanz deckt die Modellaufrufe von Import und RAG ab. | Import und RAG sind an Ollamas Anfrage- und Antwortformate gebunden. Der Dienst und seine Modelle müssen auf dem Host verfügbar sein. [Ollama für Windows](https://docs.ollama.com/windows) · [Ollama-API](https://docs.ollama.com/api/introduction) |
| LM Studio | Lokaler Betrieb auf Windows mit grafischer Modellverwaltung sowie CLI und Headless-Betrieb. Die OpenAI-kompatible API bietet Chat und Embeddings. | Für die Ollama-spezifischen Aufrufe in Import und RAG wäre eine Anbindung an die andere API nötig. Modellverfügbarkeit und Vergleichbarkeit der Messwerte müssten geprüft werden. [LM Studio Developer Docs](https://lmstudio.ai/docs/developer) |
| `llama-server` aus llama.cpp | Windows-Builds und ein per Kommandozeile konfigurierbarer Server für lokale GGUF-Modelle. OpenAI-kompatible Endpunkte für Chat und Embeddings eignen sich für skriptgesteuerte Versuche. | Auswahl der Modellartefakte und Konfiguration der Serverprozesse liegen beim Betreiber. Für Embedding- und Generierungsmodelle kann eine getrennte Serverkonfiguration nötig sein. Die Ollama-spezifischen Aufrufe müssten angepasst werden. [llama.cpp-Installation](https://github.com/ggml-org/llama.cpp/blob/master/docs/install.md) · [Server-Dokumentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) |

Bei einem Wechsel des Modelldienstes ist zu prüfen, ob Suchvektoren mit den gespeicherten Embeddings kompatibel bleiben. Eine übereinstimmende Vektordimension allein belegt diese Kompatibilität nicht. Ändert sich die Verarbeitung, gilt die Regel zur neuen Set-ID aus [Entscheidung 9.2](#92-set-konfiguration-manuell-dokumentieren).

Der Nutzen eines Serverwechsels rechtfertigt für dieses Projekt den Aufwand für API-Anbindung und Kompatibilitätsprüfung derzeit nicht.

**Betriebsort von Ollama**

- Ollama auf dem Host betreiben. Importwerkzeuge und RAG-Container können dieselbe Instanz nutzen. Der Projektstack lässt sich unabhängig vom Modelldienst neu starten. Ollama muss aus den Projektcontainern erreichbar sein.
- Ollama als Teil des Container-Stacks betreiben. Das bündelt den Start der Dienste und erfordert einen zusätzlichen Container.

Im lokalen Einzelplatzbetrieb ist der unabhängige Neustart des Projektstacks wichtiger als ein gemeinsamer Start mit dem Modelldienst.

### Entscheidung

PowerShell dient auf dem Windows-Host als Referenz für Einrichtung, Betrieb und Versuche. Podman betreibt die Projektcontainer und die isolierten Testumgebungen. Ollama läuft als Modelldienst auf dem Windows-Host. Die Pod-Topologie legt [Entscheidung 9.9](#99-gemeinsamer-pod-für-den-lokalen-betrieb) fest.

### Konsequenzen

Der Referenzaufbau setzt eine Podman-Machine unter WSL2 voraus. Ollama und die Modelle werden auf dem Host verwaltet. Isolierte Integrationstests verwenden eigene Podman-Ressourcen und greifen bei aktivierter Ollama-Integration auf den Modelldienst am Host zu. Weitere Plattformen erfordern einen eigenen Betriebsnachweis und angepasste Startanleitungen. [Verteilungssicht](7-verteilungssicht.md)

## 9.8 PostgreSQL mit pgvector als Vektorspeicher

### Status

Angenommen.

### Kontext

Die Vector-API muss Chunktexte und Embeddings dauerhaft je Chunk und Set zuordnen. Für Experimente soll sich die Ähnlichkeitssuche auf das gewählte Set und bei Bedarf auf Metadaten einzelner Chunks einschränken lassen, etwa auf Quelle, Abschnitt oder Schlagwörter. Die Distanzwerte müssen vergleichbar bleiben. Wiederholungsimporte müssen Chunks gezielt aktualisieren und überzählige Einträge entfernen können.

Die Vector-API kapselt die Datenhaltung. Set- und Metadatenfilter erlauben zusätzliche Suchvarianten innerhalb des dafür zuständigen Bausteins. [Lösungsstrategie Erweiterbarkeit](4-loesungsstrategie.md#erweiterbarkeit)

### Optionen

**Heutige Bewertung**

| Option | Vorteile | Nachteile |
|---|---|---|
| PostgreSQL mit pgvector (gewählt) | SQL kombiniert Set- und Chunk-Metadatenfilter mit Teilstringsuche und Vektordistanzen. Zusammengesetzte Schlüssel und Transaktionen unterstützen die Bestandspflege. Exakte und approximative Vektorsuche sind möglich. | PostgreSQL und die Erweiterung müssen betrieben und bei Updates aufeinander abgestimmt werden. Approximative Suche mit selektiven Filtern kann zusätzliche Index- oder Sucheinstellungen erfordern. [pgvector](https://github.com/pgvector/pgvector) |
| Qdrant | Spezialisierter Vektordienst. Chunktext, Set-Zuordnung und Chunk-Metadaten lassen sich als Payload am Vektor speichern. Payload-Filter und -Indizes unterstützen kombinierte Filter nach Set und Metadaten. | Ein eigener Dienst ist erforderlich. Zusammengesetzte Chunk-/Set-Identität, Teilstringsuche und Bereinigung müssten mit der Qdrant-API abgebildet werden. Distanzwerte und Trefferreihenfolge wären mit den bisherigen Messungen abzugleichen. [Qdrant-Filter](https://qdrant.tech/documentation/search/filtering/) |
| SQLite mit sqlite-vec | Eingebettete Datenbankdatei für den lokalen Betrieb. Die Erweiterung unterstützt Vektoren sowie Metadaten und Partitionsschlüssel für die Suche. | Die Erweiterung ist vor Version 1. Filteroperatoren in der Vektorsuche sind eingeschränkt. Die Kombination aus Set-Filter, Distanzberechnung und Bestandsbereinigung müsste für den Projektbestand geprüft werden. [sqlite-vec](https://github.com/asg017/sqlite-vec) · [Architektur der Erweiterung](https://github.com/asg017/sqlite-vec/blob/main/ARCHITECTURE.md) |

Für dieses Projekt wiegt die Kombination aus flexiblen Chunk-Metadatenfiltern, Text- und Vektorsuche sowie transaktioneller Bestandspflege schwerer als die Spezialisierung von Qdrant oder der geringere Betriebsaufwand von SQLite.

### Entscheidung

Die Vector-API verwendet PostgreSQL mit pgvector als gemeinsamen Speicher für Chunktexte, Set-Zuordnungen und Embeddings. [Regeln für Speicherung und Suche](5-3-3-vector-api-und-datenhaltung.md#regeln-für-speicherung-und-suche)

### Konsequenzen

Neuaufbau und Wiederherstellung benötigen kompatible PostgreSQL- und pgvector-Versionen. Eine weitere Embedding-Dimension erfordert eine eigene Vektortabelle, passende Indizes und eine Zuordnung zum Speicherpfad. Die vorhandenen Embeddings behalten ihre Dimension. Bei einem Technologiewechsel sind der Bestand zu übernehmen und Suchsemantik sowie Distanzwerte für Vergleichsmessungen zu prüfen.

## 9.9 Gemeinsamer Pod für den lokalen Betrieb

### Status

Angenommen. Die Zusammenführung des vollständigen lokalen Stacks ist für den 28.11.2026 dokumentiert. Das ursprüngliche Entscheidungsdatum ist unbekannt. [Changelog](../changelog.md#lokalen-stack-in-vectorpod-zusammengeführt)

### Kontext

Der Windows-/WSL-Einzelplatzbetrieb soll sich mit wenig Netzwerk- und Startkonfiguration einrichten und wieder aufnehmen lassen. Die Vector-API benötigt PostgreSQL. Die RAG-API greift auf die Vector-API und bei aktiviertem Reranking auf den Reranker zu. Import- und Abfragewerkzeuge laufen auf dem Windows-Host. [Verteilungssicht](7-verteilungssicht.md#71-infrastruktur-und-gemeinsamer-pod)

Die Pod-Topologie legt Dienstadressen und Portbindungen für die lokale Referenzumgebung auf Bereitstellungsebene fest. [Betrieb auf weiteren Plattformen](4-loesungsstrategie.md#betrieb-auf-weiteren-plattformen)

### Optionen

**Heutige Bewertung**

| Option | Vorteile | Nachteile |
|---|---|---|
| Gemeinsamer Pod | Feste interne Loopback-Adressen, ein gemeinsamer Start und eine zentrale Stelle für Host-Portzuordnungen. | Gemeinsamer Portbereich, keine Netzwerkgrenze zwischen den Diensten und gemeinsame Auswirkungen bei einem Pod-Stopp. |
| Getrennte Pods oder Container in konfigurierten Netzen | Dienste lassen sich auf Netzwerkebene gezielter voneinander abschirmen. Interne Ports und Lebenszyklen sind pro Einheit unabhängig. | Dienstadressen, Netzwerkzugehörigkeiten und Startabläufe müssen separat konfiguriert werden. |

### Entscheidung

PostgreSQL/pgvector, Vector-API, RAG-API und der optionale Reranker laufen als einzelne Container im gemeinsamen Pod `vectorpod`. Für den lokalen Einzelplatzbetrieb haben feste Loopback-Adressen und ein gemeinsamer Start Vorrang vor separaten Netzwerkgrenzen und unabhängigen Pod-Lebenszyklen.

### Konsequenzen

- Die Container erreichen interne Dienste über `127.0.0.1`. Veröffentlichte Hostports sind an Windows-Loopback gebunden. Innerhalb des Pods sind die geöffneten Dienstports für alle enthaltenen Container erreichbar. Die Zugangskontrollen der Dienste gelten weiterhin.
- Jeder Dienst braucht im Pod einen eigenen Port. Geänderte Host-Portzuordnungen erfordern einen Neuaufbau des Pods.
- Ein Pod-Stopp unterbricht alle enthaltenen Dienste. Einzelne API-Container lassen sich separat ersetzen. PostgreSQL-Daten liegen in einem Named Volume, das bei einem Pod-Neuaufbau wieder eingebunden wird. [Verteilungssicht](7-verteilungssicht.md#73-ports-und-netzwerkgrenzen)

## 9.10 Monitoring über strukturierte Ereignisse

### Status

Angenommen am 09.12.2026. Vorgeschlagen am 08.12.2026. Ergänzung um die zentrale Logsuche angenommen am 13.12.2026.

### Kontext

Einzelne RAG-Anfragen sollen interaktiv nachvollziehbar sein. Für den Vergleich von Versuchsreihen sollen vorbereitete Dashboards auch ohne SQL-Kenntnisse nutzbar sein. Diese Bedienbarkeit hat Vorrang vor einem möglichst geringen lokalen Betriebsaufwand. [Lösungsstrategie](4-loesungsstrategie.md#beobachtbarkeit) · [Prüfszenarien](10-qualitaetsanforderungen.md#beobachtbarkeit)

### Optionen

- **OpenTelemetry, Tempo und Grafana** bieten eine Trace-Zeitachse mit verschachtelten Aufrufen sowie Dashboards auf Basis von TraceQL. Tempo und Grafana erfordern zusätzliche Bereitstellung. [Grafana-Tempo-Datenquelle](https://grafana.com/docs/grafana/latest/datasources/tempo/) · [TraceQL-Metriken](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/)
- **Loki und Grafana** ermöglichen Logsuche und Dashboards. Die Aufrufhierarchie muss aus den einzelnen Logereignissen rekonstruiert werden. [Loki-Datenquelle](https://grafana.com/docs/grafana/latest/datasources/loki/)
- **JSON Lines und DuckDB** ermöglichen flexible lokale Analysen ohne zusätzlichen Serverdienst. Ad-hoc-Auswertungen setzen SQL-Kenntnisse voraus. Für eine Trace-Zeitachse und Dashboards braucht es eine zusätzliche Oberfläche. [DuckDB-JSON-Import](https://blobs.duckdb.org/docs/duckdb-docs.pdf#page=53)

### Entscheidung

OpenTelemetry erfasst die Laufzeiten und die Hierarchie der Aufrufe als Spans. Tempo speichert die Traces und stellt sie für Suche und Aggregation bereit. Grafana ermöglicht die interaktive Suche nach der ID, die Analyse auf der Trace-Zeitachse und den Vergleich von Betriebskennzahlen über mehrere Aufrufe hinweg. Die fachliche Laufverwaltung und der Vergleich gespeicherter Qualitätsbewertungen liegen beim [Experiment-Tracking](#912-mlflow-für-experiment-tracking-einsetzen). [Grafana-Tempo-Datenquelle](https://grafana.com/docs/grafana/latest/datasources/tempo/)

Decorators kapseln das Starten und Beenden der Spans für fachliche Verarbeitungsschritte wie Retrieval und Reranking. Dadurch bleibt die Span-Verwaltung von der fachlichen Anwendungslogik getrennt. Zwischenergebnisse wie Trefferzahlen und fachlich erkannte Fehler werden am jeweiligen Verarbeitungsschritt als Attribute oder Ereignisse erfasst. [OpenTelemetry-Instrumentierung für Python](https://opentelemetry.io/docs/languages/python/instrumentation/)

Die HTTP-Serverinstrumentierung misst jeden eingehenden Aufruf der RAG-API, der Vector-API und des Rerankers. Das Dashboard zeigt das 95. Perzentil der serverseitigen Dauer je Dienst, HTTP-Methode und Routenvorlage einschließlich der Actuator-Endpunkte. Einzelne Aufrufe behalten ihre Dauer und Request-ID im Trace. Die RAG-API gibt Trace-Kontext und Versuchskennung weiter. Bei Zielen ohne eigene Instrumentierung, etwa Ollama, misst sie jeden HTTP-Versuch selbst. Bei Verbindungsfehlern und Timeouts erfasst sie je Versuch auch Dauer und Fehlermeldung aus Aufrufersicht, damit die Diagnose selbst ohne passenden Server-Span vollständig ist. [W3C Trace Context](https://www.w3.org/TR/trace-context/) · [BEO-01 bis BEO-03](10-qualitaetsanforderungen.md#beobachtbarkeit)

Für die Suche in Anwendungslogs liest Grafana Alloy die strukturierten API-Logs aus dem Journal der Podman-Machine und sendet sie an Loki. Grafana Explore stellt diese Logs über eine eigene Datenquelle bereit. Die bereits verwendete Request-ID verbindet die Logsuche mit der Trace-Suche. Für die Sammlung ist der Journal-Logtreiber der API-Container maßgeblich. Dadurch bleibt die Logweiterleitung außerhalb des API-Prozesses. [Alloy-Journalquelle](https://grafana.com/docs/alloy/latest/reference/components/loki/loki.source.journal/) · [Loki-Datenquelle](https://grafana.com/docs/grafana/latest/datasources/loki/)

### Konsequenzen

- Der lokale Betrieb umfasst Tempo, Loki, Alloy, Grafana und die vorbereiteten Dashboards in einem eigenen Monitoring-Pod. Die Nutzung der Dashboards erfolgt über grafische Filter. TraceQL dient der Trace-Auswertung, LogQL der Logsuche. [Verteilungssicht](7-verteilungssicht.md#76-monitoring-pod)
- Für die Einzelfallanalyse werden alle Anfragen erfasst. Loki verwendet `service` als Label. Die Request-ID bleibt ein Feld der JSON-Zeile. Die Aufbewahrung der Logs ist in der Verteilungssicht festgelegt.
- Dashboards kennzeichnen die Messperspektive und zählen jeden Aufrufversuch einmal, auch wenn zu einem clientseitigen Timeout ein Server-Span vorliegt.

## 9.11 Leere Dokumenttexte beim Reranking zulassen

**Status** · akzeptiert

`POST /rerank` bewertet auch leere und ausschließlich aus Leerraum bestehende Strings. Die direkte Evaluation kann damit die vorgegebene Treffermenge einschließlich ihrer ursprünglichen Indizes untersuchen. Der reguläre Retrievalpfad und die Kontextbildung schließen leere Treffertexte weiterhin aus. Eine leere Dokumentliste löst keinen Modellaufruf aus. [Bausteinsicht](5-3-4-ollama-und-reranker.md#534-ollama-und-reranker)

## 9.12 MLflow für Experiment-Tracking einsetzen

### Status

Angenommen am 22.12.2026.

### Kontext

Der Experimentator soll abgeschlossene RAG-Bewertungen lokal dauerhaft speichern, ihre Bewertungsgrundlagen später abrufen und ausgewählte Läufe grafisch vergleichen können. Die Unterscheidung zwischen „nicht erhoben“, „nicht bewertbar“ und einer gemessenen Null gehört zur fachlichen Auswertung. `evaluate` verantwortet die fachliche Bewertung. Grafana dient der Diagnose einzelner Aufrufe und der Auswertung von Betriebskennzahlen. [EVAL-09](../requirements/EVAL-09.md) · [EVAL-10](../requirements/EVAL-10.md)

### Optionen

- **MLflow** übernimmt Laufverwaltung, persistente Ablage von Metriken und Parametern sowie deren Vergleich. Ein lokaler Einzelplatzbetrieb mit SQLite ist möglich. Die Standard-Metriktabelle benötigt ergänzende Statusparameter zur fachlichen Einordnung fehlender Werte. [MLflow Tracking](https://mlflow.org/docs/latest/tracking/index.html)
- **ClearML** bietet einen Vergleich ausgewählter Tasks mit Konfigurationen und skalaren Metriken. Sein selbst gehosteter Server bringt zusätzliche Speicherdienste mit. [ClearML-Vergleich](https://clear.ml/docs/latest/docs/webapp/webapp_exp_comparing/) · [ClearML-Server](https://clear.ml/docs/latest/docs/deploying_clearml/clearml_server_config/)
- **Aim** bietet ein lokales Repository und einen grafischen Explorer mit Schwerpunkt auf Metrikreihen. Die Darstellung einzelner Endwerte mit ihren Bewertungsgrundlagen hätte eine eigene Eignungsprüfung erfordert. [Aim Metrics Explorer](https://github.com/aimhubio/aim/blob/main/docs/source/ui/pages/explorers.md)
- **Opik** bringt Datensatzversionierung und den Vergleich von LLM-Evaluationen mit. Der lokale Compose-Stack und das Modell aus Datensatz, Einzelfällen und Scores gehen über die hier benötigte Verwaltung bereits berechneter Laufaggregate hinaus. [Opik-Evaluation](https://www.comet.com/docs/opik/evaluation/concepts) · [Lokaler Betrieb](https://www.comet.com/docs/opik/self-host/local_deployment/)

### Entscheidung

MLflow wird lokal für Laufverwaltung, dauerhafte Ablage und grafischen Vergleich eingesetzt. `evaluate` übergibt die ursprünglich ermittelten Werte, die wirksame Konfiguration und die Bewertungsgrundlagen einschließlich Datenständen, Belegabdeckung und Zahl bewertbarer Fragen. Recall-Werte mit unterschiedlichem k erhalten eigene Metrikschlüssel. Der frei vergebene Name der Versuchskonfiguration wird als `experiment_config_name` gespeichert. Der Experimentator verantwortet die Zuordnung zum Inhalt der Konfiguration und vergibt für fachliche Änderungen einen neuen Namen.

Der Tracking-Dienst läuft im separaten Podman-Container `mlflow`. Für den Einzelplatzbetrieb speichert er Laufdaten in SQLite und Artefakte im lokalen Dateisystem. Beide liegen in einem persistenten Named Volume. Die ebenfalls betrachtete Nutzung des vorhandenen PostgreSQL würde den historischen Abruf an die Verfügbarkeit von `vectordb` in `vectorpod` binden. SQLite hält den Tracking-Dienst davon unabhängig. [Verteilungssicht](7-verteilungssicht.md#77-mlflow-tracking)

Die Pflichtschlüssel für Bewertungsergebnisse sind `mrr`, `recall_at_<k>`, `answer_correctness` und `no_context_count`. Pro Lauf ist ausschließlich der Recall-Schlüssel zum konfigurierten `top_k` vorgesehen. Die Laufzeitmetriken in Sekunden verwenden die Schlüssel `avg_retrieval_duration_seconds`, `avg_reranking_duration_seconds`, `avg_generation_duration_seconds` und `avg_total_duration_seconds`. [MLflow-Datenvertrag](5-3-7-mlflow.md#mlflow-datenvertrag)

Ein Messwert einschließlich `0` steht unter **Metrics**. Bei fehlender Bewertbarkeit steht ausschließlich der Parameter `<Metrikschlüssel>_status` mit dem Wert „nicht bewertbar“ unter **Parameters**. Fehlen beide Einträge, gilt die Metrik bei einem abgeschlossenen Lauf als „nicht erhoben“. Das gilt auch für spätere Zusatzmetriken in älteren Läufen. Vor `FINISHED` gleicht `evaluate` die gespeicherten Werte und Statusparameter mit dem erwarteten Laufergebnis ab. Für die Reranking-Laufzeit erwartet der Client einen Messwert genau dann, wenn Reranking mindestens einmal ausgeführt wurde. Andernfalls müssen Messwert und Statusparameter fehlen. Die Browserabnahme prüft die Unterscheidbarkeit der Zustände in der MLflow-Standardansicht. [Laufabschluss](5-3-7-mlflow.md#mlflow-lauf-abschließen) · [MLflow-Abnahme](5-3-7-mlflow.md#technische-abnahme-der-mlflow-anbindung)

Der reguläre Vergleich verwendet abgeschlossene Läufe. Der Experimentator grenzt die Laufübersicht des Experiments in MLflow auf `FINISHED` ein, markiert die gewünschten Läufe und öffnet **Compare**. `evaluate` setzt `FINISHED` nach dem Rückleseabgleich von Laufdaten und Konfigurationsartefakt. Unvollständige Läufe bleiben außerhalb dieser Auswahl und können nach Prüfung manuell gelöscht werden. Fehlt die Antwort auf den Abschlussaufruf, fragt `evaluate` den Status derselben Lauf-ID bei MLflow ab. MLflow liefert den gespeicherten Status. Ein bestätigtes `FINISHED` wertet die CLI als Erfolg. [Laufzeitsicht](6-laufzeitsicht.md#abgeschlossene-läufe-vergleichen)

### Konsequenzen

- `evaluate` benötigt eine MLflow-Anbindung und eine Zuordnung von Metriken zu Statusparametern. Die fachliche Berechnung bleibt bei `evaluate`.
- Zusatzmetrikschlüssel müssen stabil sein und die MLflow-Namensregeln erfüllen.
- Fehlende numerische Werte können in der Metriktabelle als `NaN` erscheinen. Ein vorhandener Statusparameter kennzeichnet dann die fehlende Bewertbarkeit.
- Der Langzeitabruf setzt persistente MLflow-Speicherung voraus und ist unabhängig von der Aufbewahrung der Betriebslogs und Traces.

## 9.13 Gold-Chunk-Zuordnung als versioniertes JSON-Artefakt speichern

### Status

Angenommen am 22.12.2026.

### Kontext

Die Zuordnung von Referenzbelegen zu Chunk-IDs wird für mehrere Bewertungsdurchläufe wiederverwendet. Der Import kennt bereits versionierte, explizit ausgewählte Zwischenartefakte pro Dokument. Ein Wiederholungsimport kann unter derselben Embedding-Set-ID Chunktexte aktualisieren und überzählige Chunks löschen. Die Gold-Chunk-Zuordnung kann mehrere Dokumente und Referenzdateien umfassen. [Importkonzept](8-4-importkonzept.md) · [EVAL-09](../requirements/EVAL-09.md)

### Optionen

- **Selbstständiges JSON-Artefakt** folgt der expliziten Wiederverwendung des Imports und fasst Referenzinhalte und Zuordnung für mehrere Dateien zusammen. Der Experimentator wählt eine Datei für die Bewertung aus.
- **JSON-Artefakt nur mit Chunk-Zuordnung** hält den Referenzdatensatz getrennt. Jeder Bewertungsdurchlauf müsste die ursprünglichen Referenzdateien erneut einlesen und mit der Zuordnung abgleichen.
- **Einträge in Importartefakten** halten die Zuordnung nahe am jeweiligen Dokument. Die Auswertung müsste Zuordnungen über mehrere Artefakte zusammenführen und Änderungen am Referenzdatensatz in diesen Artefakten nachziehen.
- **Tabelle im Vektorspeicher** erlaubt zentrale Abfragen. Sie erfordert ein Schema, eine API und Regeln für die Lebensdauer der Zuordnungen bei Importen.
- **MLflow-Artefakt als primärer Speicher** hält die Zuordnung bei den Versuchsläufen. Die Vorbereitung und Auswahl wären dadurch bereits vor der fachlichen Bewertung an MLflow gebunden.

### Entscheidung

Das Modul `prepare-gold` erstellt auf ausdrückliche Anforderung ein separates lokales JSON-Artefakt aus den Referenzdateien und dem vollständig importierten Bestand der Vector-API. Es übernimmt die vollständigen Fragen, Soll-Antworten und Belege zusammen mit den Treffern je Beleg und den eindeutigen Gold-Chunk-IDs je Frage. Formatversion, Erstellungszeitpunkt, Identität des Referenzstands, Embedding-Set-ID und der angegebene Dokumentstand halten die Herkunft fest.

Das Artefakt bildet die Schnittstelle zum getrennten Modul `run`. Der Experimentator wählt es zusammen mit der Versuchskonfiguration explizit aus. `run` entnimmt die Referenzinhalte und Gold-Chunk-IDs derselben Datei.

Der Experimentator vergibt für jede neue Zuordnung einen eindeutigen Dateinamen und bewahrt die verwendeten Dateien unverändert in seiner lokalen Ablage auf. Der MLflow-Lauf speichert den Dateinamen als `gold_artifact_name` zusammen mit den Bewertungsgrundlagen. Dieser Name ist der Verweis auf die lokal aufbewahrte Zuordnung. Benennung und Aufbewahrung liegen in der Verantwortung des Experimentators. [Gold-Chunk-Artefakt](5-3-6-evaluate.md#schema-v1-des-gold-chunk-artefakts) · [MLflow-Datenvertrag](5-3-7-mlflow.md#mlflow-datenvertrag) · [Laufzeitsicht](6-laufzeitsicht.md#64-referenzdatensatz-auswerten)

### Konsequenzen

- Beide Module prüfen Format und interne Konsistenz über dasselbe Artefaktmodell. `run` prüft die Embedding-Set-ID gegen die Versuchskonfiguration. Die Übereinstimmung mit dem aktuellen Chunkbestand desselben Sets liegt in der Verantwortung des Experimentators.
- Nach Änderungen der Referenzdateien oder nach einem abgeschlossenen Import mit geändertem Chunkbestand stößt der Experimentator eine neue Vorbereitung an und wählt das neue Artefakt für weitere Bewertungen. Frühere MLflow-Läufe behalten den Bezug zur damals verwendeten lokalen Zuordnung.
- Geht eine lokale Datei verloren, bleiben die gespeicherten Bewertungsgrundlagen und Metrikwerte in MLflow abrufbar. Die detaillierte Belegzuordnung erfordert das lokale Artefakt.
- Die Belegsuche fällt bei der Vorbereitung an. Bewertungsdurchläufe verwenden die gespeicherten IDs.

## 9.14 Answer Correctness mit G-Eval bewerten

### Status

Angenommen am 22.12.2026.

### Kontext

EVAL-09 verlangt eine Antwortbewertung, die sowohl die Übereinstimmung mit der Soll-Antwort als auch die Stützung der Tatsachenbehauptungen durch den tatsächlich übergebenen Quellenkontext berücksichtigt. Für den lokalen Betrieb soll dafür ein vorhandenes Bewertungsframework mit einem lokalen Ollama-Modell eingesetzt werden können. [EVAL-09](../requirements/EVAL-09.md)

### Optionen

- **DeepEval G-Eval mit fester Rubrik** liefert einen Gesamtwert und eine Begründung. Das Modell nimmt die Einstufung auf der Skala vor. Die Höhe des Abzugs kann zwischen Wiederholungen schwanken.
- **Aussagenbasierte Bewertung mit fester Formel** macht Soll-Abdeckung und Belegstützung getrennt nachvollziehbar. Die Berechnung hängt von vollständigen und korrekt zugeordneten Aussagenlisten ab.

### Entscheidung

`evaluate` bewertet Answer Correctness mit DeepEval G-Eval und dem lokal über Ollama betriebenen Bewertermodell `gemma4:e4b`. Für jede generierte Antwort erhält G-Eval Frage, Soll-Antwort, Ist-Antwort und den Quellenkontext, der dem Antwortmodell tatsächlich übergeben wurde. Die versionierte Rubrik verwendet feste Bewertungsschritte für Soll-Abdeckung und Quellenstützung und gewichtet beide gleich. Sie berücksichtigt unbelegte Zusatzbehauptungen auch dann, wenn der Kontext ihnen nicht widerspricht.

Der Laufwert von Answer Correctness ist das arithmetische Mittel über alle Referenzfragen. Bei `no_context` setzt `evaluate` den Fragewert auf 0 und überspringt G-Eval. Ergeben alle Fragen `no_context`, übergibt `evaluate` für `answer_correctness` den Zahlenwert `0` zur Speicherung an MLflow. Die Gold-Chunk-Zuordnung begrenzt nur die Mittelungen der Retrieval-Metriken. [ADR 9.12](#912-mlflow-für-experiment-tracking-einsetzen)

Die Auswahl stützt sich auf die fachlich richtige Rangfolge und Begründung in beiden Abnahmefällen. Der Prüfnachweis hält die verwendete Rubrik und die Vergleichsergebnisse fest. [Eignungstest](eignungstest-answer-correctness.md)

### Konsequenzen

- `evaluate` hält Bewertermodell, Bewertungsrubrik und DeepEval-Version als Bewertungsgrundlagen des Laufs fest.
- Die feste Rubrik macht die Kriterien vergleichbar. Die numerische Einstufung bleibt modellabhängig und kann bei gleicher Eingabe schwanken.
- Änderungen am Bewertermodell oder an den Bewertungsschritten erfordern einen erneuten Nachweis der Rangfolge und Begründung für S4 und S5.

## 9.15 Kontextfenster für Evaluation im Modellbetrieb festlegen

### Status

Angenommen am 26.12.2026.

### Kontext

Für EVAL-09 muss G-Eval denselben vollständigen Quellenblock erhalten, den das Antwortmodell verwendet. Beide Modellaufrufe brauchen ausreichend Platz für ihre jeweilige Eingabe und Ausgabe. Eine abgewiesene Überlänge oder eine abgeschnittene Ausgabe verhindert eine vollständige Bewertung. [EVAL-09](../requirements/EVAL-09.md) · [ADR 9.14](#914-answer-correctness-mit-g-eval-bewerten)

### Optionen

- **Kontextfenster im Modellbetrieb festlegen (gewählt).** Der Betreiber stellt das wirksame Fenster für beide Modellaufrufe ein. Die Versuchskonfiguration bleibt unabhängig davon, wie der Modellanbieter diese Einstellung bereitstellt. Der Betrieb muss ausreichend Platz für beide Aufrufe bereitstellen.
- **Kontextfenster pro Ollama-Aufruf mitsenden.** Die Anwendung könnte das Fenster über `options.num_ctx` im Request vorgeben und so je Aufruf explizit steuern. Das würde die bestehende Kopplung an Ollama als Modellanbieter verstärken. Andere Modellumgebungen können das Kontextfenster auf andere Weise steuern, wodurch zusätzliche Anpassungen nötig würden und die Kompatibilität weiter eingeschränkt wäre.

### Entscheidung

Der Betreiber legt das wirksame Kontextfenster für Antwortmodell und G-Eval-Bewerter in der Ollama-Betriebsumgebung fest. Die JSON-Versuchskonfiguration enthält kein Feld `num_ctx`. Das Kontextfenster dient als Betriebsvoraussetzung für die vollständige Verarbeitung der im Versuch gewählten Eingaben.

### Konsequenzen

- Die Betriebsumgebung muss für beide Modellaufrufe genügend Platz für Eingabe und Ausgabe bereitstellen. Bei G-Eval gehören insbesondere Soll-Antwort, Ist-Antwort und Bewertungsrubrik zur Eingabe.
- Überlänge und eine abgeschnittene Ausgabe führen zum technischen Laufabbruch vor der MLflow-Laufanlage. Der Quellenblock bleibt für beide Modellaufrufe identisch. [Bausteinsicht](5-3-6-evaluate.md#kontextgrenze-bei-generierung-und-bewertung) · [CLI-Abnahme](5-3-6-evaluate.md#technische-abnahme-von-evaluate) · [MLflow-Abnahme](5-3-7-mlflow.md#technische-abnahme-der-mlflow-anbindung)
