# IMP-02 – Importvarianten erzeugen und zur Verwendung auswählen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte dieselben Dokumente unterschiedlich aufbereiten, die Ergebnisse parallel bereithalten und für einen späteren Retrieval-Lauf gezielt einen aufbereiteten Satz auswählen.

## Fachliche Regeln

- **IMP-02-R1** Für jede Importvariante muss die Person das Chunking-Verfahren und seine Parameter, optionale Verarbeitungsschritte für die erzeugten Chunks und das Embedding-Modell wählen können. Keyword-Anreicherung ist ein Beispiel für einen solchen Verarbeitungsschritt.
- **IMP-02-R2** Unterschiedlich aufbereitete Varianten derselben Dokumente müssen parallel verfügbar und einzeln auswählbar sein. Das Retrieval verwendet bei der Auswahl ausschließlich die Chunks der gewählten Variante und für die Frage das zu dieser Variante gehörende Embedding-Modell.
- **IMP-02-R3** Die entstandenen Chunks, Anreicherungen und Embeddings müssen eindeutig der jeweiligen Importvariante und den tatsächlich verwendeten Einstellungen zugeordnet sein. Dazu gehören die wirksamen Standardwerte. Die Zuordnung zum Quelldokument und das Ergebnis eines Dokumentimports richten sich nach IMP-01.

## Abnahmebeispiele

### IMP-02-S1 – Importvarianten desselben Texts auswählen (R1–R3)

- **Gegeben** ist dieselbe Fassung eines Texts über Hannibals Alpenüberquerung für drei Aufbereitungen. Variante A verwendet 1.000 Zeichen pro Chunk mit 150 Zeichen Überlappung, keine Anreicherung und Embedding-Modell A. Variante B verwendet 600 Zeichen mit 100 Zeichen Überlappung, Keyword-Anreicherung und Modell A. Variante C verwendet die gleiche Chunk-Aufbereitung wie B und Embedding-Modell B.
- **Wenn** die Person die drei Varianten importiert und anschließend B und C nacheinander für dieselbe Retrieval-Frage auswählt,
- **Dann** bleiben alle drei Varianten verfügbar. Die Abfragen verwenden jeweils die Chunks und das Embedding-Modell der gewählten Aufbereitung. Für die verwendeten Daten sind das Quelldokument und die wirksamen Chunking-, Nachbearbeitungs- und Embedding-Einstellungen der jeweiligen Variante nachvollziehbar.

## Prüfnachweis

- **Vorgesehen** Die Varianten über den regulären Importablauf mit einem isolierten Testkorpus erzeugen. Ihre parallele Verfügbarkeit, die Zuordnung der gespeicherten Daten zu den tatsächlichen Einstellungen und die Verwendung der ausgewählten Variante am regulären Retrieval-Einstieg prüfen.
- **Belegt** Zwei isolierte Podman-Prüfungen mit Ollama und der Vector-API bestätigten am 18.12.2026 den parallelen Import derselben Quelle mit unterschiedlichen Chunking-Einstellungen und wahlweiser Keyword-Anreicherung sowie die gezielte Suche im jeweils gewählten Bestand.
- **Modellwahl belegt** Ein weiterer isolierter Lauf importierte denselben Hannibal-Text bei gleicher Aufbereitung mit `snowflake-arctic-embed2` und `bge-m3`. Beide Varianten blieben verfügbar. Je Variante wurde dieselbe Frage mit dem passenden Modell eingebettet und der Fragevektor an `/evaluate/retrieve` übergeben. Die RAG-API verwendete den übergebenen Vektor und lieferte den Hannibal-Chunk aus dem jeweils gewählten Bestand. Die laufende Datenbank war an der Prüfung nicht beteiligt.
