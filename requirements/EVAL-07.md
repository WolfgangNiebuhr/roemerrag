# EVAL-07 – Fehlgeschlagene Versuchsläufe untersuchen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte den Fehler eines Versuchslaufs erkennen, beheben und die Frage erneut stellen können.

## Fachliche Regeln

- **EVAL-07-R1** Ein fehlgeschlagener Lauf muss mit seiner Konfiguration erkennbar sein. Der fehlgeschlagene Schritt und der bekannte Fehlergrund müssen nachvollziehbar sein. Ist die Ursache unbekannt, muss das erkennbar sein.
- **EVAL-07-R2** Für die Diagnose genügt die Fehlerinformation aus R1. Zwischenergebnisse und Zeitwerte sind beim fehlgeschlagenen Lauf entbehrlich. Nach der Fehlerbehebung startet die Person einen neuen Lauf, indem sie die Frage erneut stellt. Für den späteren Abruf des Laufprotokolls gilt EVAL-08.

## Abnahmebeispiele

### EVAL-07-S1 – Reranking schlägt nach erfolgreichem Retrieval fehl (R1, R2)

- **Gegeben** ist die Hannibal-Frage aus EVAL-06 mit drei angeforderten Treffern. Das Retrieval gelingt. Beim anschließenden Reranking verstreicht die Wartezeit ohne Ergebnis.
- **Wenn** die Person den fehlgeschlagenen Lauf untersucht,
- **Dann** erkennt sie die verwendete Konfiguration, das Reranking als fehlgeschlagenen Schritt und die Zeitüberschreitung als bekannten Fehlergrund. Nach Behebung des Fehlers kann sie die Frage erneut stellen und damit einen neuen Lauf starten.

## Prüfnachweis

- **Vorgesehen** Am regulären Versuchseinstieg nach erfolgreichem Retrieval einen Reranking-Ausfall auslösen. Die Zuordnung von Konfiguration, fehlgeschlagenem Schritt und Fehlergrund prüfen. Nach Behebung des Fehlers dieselbe Frage erneut stellen und prüfen, ob ein neuer Lauf startet.
- **Belegt** Ausstehend.
