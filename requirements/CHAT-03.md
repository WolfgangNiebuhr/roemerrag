# CHAT-03 – Technische Ausfälle verständlich melden

- **Ebene** Geschichts-Chat
- **Status** Bestätigt
- **Nutzungsziel** Eine Person möchte erkennen, ob die verfügbaren Quellen die Frage offenlassen oder ob ein technischer Ausfall die Antwort verhindert hat.

## Fachliche Regeln

- **CHAT-03-R1** Scheitert die Quellensuche, muss der Chat verständlich mitteilen, dass die Suche technisch fehlgeschlagen ist.
- **CHAT-03-R2** Scheitert die Antworterstellung nach erfolgreicher Quellensuche, muss der Chat verständlich mitteilen, dass die Antworterstellung technisch fehlgeschlagen ist. Die Meldung genügt ohne die Ausgabe gefundener Textausschnitte.
- **CHAT-03-R3** Der Chat muss technische Fehler von einer Quellenlücke unterscheiden. Bei einem technischen Fehler darf er keine fehlenden Belege als Grund für die ausbleibende Antwort nennen. Bei erfolgreicher Verarbeitung mit lückenhaften Quellen gilt CHAT-01.

## Abnahmebeispiele

Für beide Fehlerfälle lautet die Frage „Wer überquerte mit seinem Heer die Alpen, und wie viele Soldaten hatte er dabei?“

### CHAT-03-S1 – Quellensuche fällt aus (R1, R3)

- **Gegeben** ist ein technischer Ausfall der Quellensuche, etwa eine Zeitüberschreitung.
- **Wenn** die Person die Frage über den regulären Antwortablauf stellt,
- **Dann** meldet der Chat verständlich, dass die Quellensuche nicht abgeschlossen werden konnte und die Frage deshalb gerade unbeantwortet bleibt. Die Meldung enthält keine Aussage darüber, ob die Quellen einen Beleg enthalten.

### CHAT-03-S2 – Antworterstellung fällt nach erfolgreicher Suche aus (R2, R3)

- **Gegeben** ist eine erfolgreiche Quellensuche, die einen Beleg für Hannibals Überquerung liefert. Die anschließende Antworterstellung scheitert technisch.
- **Wenn** die Person die Frage über den regulären Antwortablauf stellt,
- **Dann** meldet der Chat verständlich, dass die Antworterstellung fehlgeschlagen ist. Gefundene Textausschnitte sind für diese Meldung entbehrlich. Der Chat gibt die Quellenlage nicht als Ursache an.

## Prüfnachweis

- **Vorgesehen** Die beiden Ausfälle getrennt am regulären Antwortablauf prüfen und die sichtbaren Meldungen mit dem Fall der erfolgreichen Verarbeitung bei lückenhafter Quellenlage aus CHAT-01-S1 abgleichen.
- **Belegt** Ein isolierter Podman-Test am 18.12.2026 rief `interact.py` als normalen CLI-Prozess gegen die RAG-API mit Ollama auf. Bei gestoppter Test-Vector-API meldete die CLI „Quellensuche fehlgeschlagen“. Bei fehlendem Antwortmodell nach erfolgreicher Suche meldete sie „Antworterstellung fehlgeschlagen“. Beide Aufrufe endeten mit Exitcode 1. Bei erfolgreicher Suche mit einer Hannibal-Quelle ohne Truppenstärke erschien die Quellenlücke im Antwortbereich und der Aufruf endete mit Exitcode 0.
