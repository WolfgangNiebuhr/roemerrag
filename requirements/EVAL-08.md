# EVAL-08 – Frühere Versuchsläufe und Fehler im Protokoll nachsehen

- **Ebene** Experimentier- und Lernsystem
- **Status** Bestätigt
- **Nutzungsziel** Eine experimentierende Person möchte später kurz nachsehen, welche Versuchsläufe stattgefunden haben und welche Fehler dabei aufgetreten sind.

## Fachliche Regeln

- **EVAL-08-R1** Ein einfaches Protokoll hält je Lauf fest, wann er stattgefunden hat, welcher Versuch ausgeführt wurde und ob der Lauf erfolgreich war. Bei einem Fehler sind der betroffene Schritt und der bekannte Fehlergrund aus EVAL-07 erkennbar.
- **EVAL-08-R2** Für das spätere Nachsehen genügt dieses Protokoll. Die detaillierten Zwischenergebnisse müssen dafür nicht aufbewahrt werden. Eine erneute Ausführung beginnt mit einer neuen, von der Person gestellten Anfrage.

## Abnahmebeispiele

### EVAL-08-S1 – Erfolgreichen und fehlgeschlagenen Lauf nachsehen (R1, R2)

- **Gegeben** sind ein abgeschlossener Hannibal-Versuch mit zwei angeforderten Treffern und ein fehlgeschlagener Versuch mit drei angeforderten Treffern, bei dem das Reranking eine Zeitüberschreitung meldete.
- **Wenn** die Person später das Protokoll einsieht,
- **Dann** kann sie die beiden Läufe anhand ihres Zeitpunkts und der jeweiligen Variante unterscheiden. Beim fehlgeschlagenen Lauf sind das Reranking und die Zeitüberschreitung erkennbar. Für einen neuen Versuch stellt die Person die Frage erneut.

## Prüfnachweis

- **Vorgesehen** Am regulären Versuchseinstieg einen erfolgreichen und einen fehlgeschlagenen Lauf durchführen. Anschließend prüfen, ob beide Einträge mit Zeitpunkt, Variante und Status sowie der Fehler mit Schritt und bekanntem Grund im Protokoll nachvollziehbar sind.
- **Belegt** Am 18.12.2026 unterschied das Abschlussprotokoll der isolierten Podman-RAG-API zwei erfolgreiche `/process`-Läufe mit Treffergrenzen 2 und 3. Ein dritter Lauf mit Treffergrenze 3 endete bei der Generierung mit einem fehlenden Antwortmodell. Der Abschlusseintrag enthielt die Variante, den Fehlerstatus, den Schritt und den Problemtyp. Der Test prüfte die Containerlogs und verwendete einen Modellfehler als Abwandlung des Zeitüberschreitungsfalls.
- **Live belegt** Am 18.12.2026 lieferten zwei `/process`-Aufrufe im laufenden System mit Treffergrenzen 2 und 3 den protokollierten Status `ok`. Der absichtlich fehlgeschlagene Lauf zeigte `error` mit Schritt `generation` und Grund `model-unavailable`. Alle drei Einträge enthielten die wirksame Variante und waren über die Abfrage des Grafana-Logpanels in Loki abrufbar. Die Logeinträge enthielten keine Zwischenergebnisse. [Rollout und Prüfumfang](../changelog.md#eval-08-in-der-laufenden-rag-api-geprüft)
