# IMP-01 – Ergebnis eines Dokumentimports nachvollziehen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte erkennen, wie der Import eines Dokuments ausgegangen ist, und bei einem Abbruch die bis dahin gespeicherten Chunks untersuchen können.

## Fachliche Regeln

- **IMP-01-R1** Für den einzelnen Import müssen das Quelldokument mit seinem Versionsstand, das Importergebnis und die Zuordnung der durchsuchbaren Chunks zum Dokument erkennbar sein. Die Zahl der durchsuchbaren Chunks ist je Dokument nachvollziehbar. Für die wirksamen Verarbeitungseinstellungen gilt IMP-02.
- **IMP-01-R2** Bei einem fehlgeschlagenen oder teilweisen Import muss der betroffene Verarbeitungsschritt erkennbar sein. Bereits gespeicherte Chunks können für einen Diagnoselauf abgefragt werden.

Die experimentierende Person verantwortet die Dokumentbasis ihres Vergleichs gemäß der Regel zur Versuchskonfiguration. Eine dokumentübergreifende Übersicht oder Konsistenzprüfung des Importstands ist nicht gefordert.

## Abnahmebeispiele

### IMP-01-S1 – Erfolgreichen Dokumentimport nachvollziehen (R1)

- **Gegeben** ist eine bestimmte Fassung eines Texts über Hannibals Alpenüberquerung.
- **Wenn** die Person den Text importiert und der Import abgeschlossen wird,
- **Dann** kann sie das Importergebnis, die Fassung des Texts und die zugehörigen durchsuchbaren Chunks nachvollziehen.

### IMP-01-S2 – Chunks nach einem Importabbruch untersuchen (R1, R2)

- **Gegeben** ist ein Import des Hannibal-Texts, der nach dem Speichern der ersten Chunks beim Embedding abbricht.
- **Wenn** die Person den Import untersucht und eine Retrieval-Frage zur Alpenüberquerung ausführt,
- **Dann** erkennt sie den Abbruch beim Embedding. Die Anfrage kann die bereits gespeicherten Chunks dieses Imports zurückgeben.

## Prüfnachweis

- **Vorgesehen** Ein Dokument über den regulären Importablauf abschließen. In einem separaten Lauf einen Fehler nach dem Speichern der ersten Chunks auslösen. Importergebnis, Fehlerphase und Abruf der bereits gespeicherten Chunks über den regulären Retrieval-Einstieg prüfen.
- **Belegt** Am 18.12.2026 erfüllten zwei isolierte Podman-Prüfungen mit Ollama und der Vector-API die Szenarien IMP-01-S1 und S2. Der vollständige Import machte alle drei Chunks durchsuchbar. Beim zweiten Import wurde für den dritten Chunk gezielt ein fehlendes Embedding-Modell angefragt. Der Import meldete den Abbruch in der Phase `embedding` bei Chunk 3. Die Suche lieferte weiterhin die beiden zuvor gespeicherten Chunks. Das Importartefakt wies in beiden Fällen die Quelle und ihren Versionsstand aus.
