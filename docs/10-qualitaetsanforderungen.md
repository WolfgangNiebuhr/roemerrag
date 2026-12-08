<!--

purpose: "Architekturrelevante Qualitätsanforderungen anhand prüfbarer Szenarien konkretisieren."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Die wichtigsten Qualitätsziele aus Kapitel 1 verlinken und hier durch konkrete Szenarien präzisieren. Weitere Qualitätsanforderungen nur aufnehmen, wenn sie Architekturentscheidungen beeinflussen."
  - "Je Szenario eine stabile Kennung, Auslöser und relevante Bedingungen sowie die erwartete Reaktion und ein überprüfbares Erfolgskriterium festhalten. Festgelegte Zielkriterien beschreiben."
  - "Bei Bedarf die Szenarien nach Qualitätsmerkmal gruppieren und priorisieren. Einen Qualitätsbaum nur ergänzen, wenn er die Übersicht verbessert. Lösungsansätze in Kapitel 4 und Prüfverfahren in Kapitel 8.1 pflegen."
  - "Qualitätsanforderungen als Sollzustand formulieren. Ist-Berichte und offene Zielpunkte gehören nicht in dieses Kapitel. Prüf- und Änderungsnachweise ausschließlich in ../changelog.md pflegen."

-->

# 10 Qualitätsanforderungen

Die folgenden Prüfszenarien konkretisieren die [Qualitätsziele aus Kapitel 1](1-einfuehrung-und-ziele.md#12-qualitätsziele) durch überprüfbare Soll-Kriterien. Die [Lösungsstrategie](4-loesungsstrategie.md) erläutert die Architekturansätze, das [Testkonzept](8-1-testkonzept.md) legt die Teststufen fest.

## Erweiterbarkeit

| Szenario | Stimulus | Reaktion | Reaktionsmaß |
|---|---|---|---|
| <a id="erw-01-strategie-ergänzen"></a>**ERW-01 Strategie ergänzen** | Der Experimentator ergänzt eine Chunking-, Anreicherungs- oder Retrievalstrategie. | Die Änderungen bleiben auf die betroffene Verarbeitung und ihre Konfiguration begrenzt. Die neue Strategie lässt sich gezielt auswählen. | Eine neue und eine bestehende Variante lassen sich über denselben vorgesehenen Ablauf ausführen und vergleichen. |
| <a id="erw-02-experimente-vergleichen"></a>**ERW-02 Experimente vergleichen** | Der Experimentator wiederholt einen Versuch oder ändert gezielt einen Parameter wie Suchmetrik, Reranker oder Antwortmodell. | Die wirksamen Einstellungen sind nachvollziehbar. Datenvarianten bleiben getrennt verfügbar. Vorhandene Zwischenergebnisse lassen sich für unveränderte Schritte wiederverwenden. | Set, Modelle und wirksame Versuchsparameter sind beiden Läufen eindeutig zugeordnet. Bei einer gezielten Einzeländerung ist genau diese Änderung aus den dokumentierten Konfigurationen erkennbar. |

## Testbarkeit

| Szenario | Stimulus | Reaktion | Reaktionsmaß |
|---|---|---|---|
| <a id="tst-01-verarbeitungswege-absichern"></a>**TST-01 Verarbeitungswege absichern** | Ein Experiment wird ergänzt oder ein bestehender Verarbeitungsweg dafür geändert. | Tests sichern die betroffenen Schnittstellenvorgaben vor der Änderung ab. Sie decken den neuen Ablauf und seine relevanten Fehlerfälle ab. | Die bestehenden containerfreien Tests und die betroffenen Integrationstests bestehen. Für die neuen Verarbeitungswege und ihre relevanten Fehlerfälle liegen Prüffälle vor. |
| <a id="tst-02-lokalen-bestand-bei-prüfungen-schützen"></a>**TST-02 Lokalen Bestand bei Prüfungen schützen** | Der Experimentator startet eine Integrationstestreihe bei laufendem regulärem Stack. | Die Tests verwenden eigene Container, Ports und Datenbestände. Die Bereinigung erfasst die Ressourcen des Testlaufs. | Der reguläre Stack bleibt erreichbar. Der Testlauf verändert seine Container, Volumes und gespeicherten Chunks nicht. |
| <a id="tst-03-störung-einem-verarbeitungsschritt-zuordnen"></a>**TST-03 Störung einem Verarbeitungsschritt zuordnen** | Bei der Prüfung eines Anfrage- oder Importablaufs fällt eine Abhängigkeit aus oder antwortet ungültig. | Der Aufrufer erhält eine Fehlermeldung. Die Diagnose ordnet den Fehler dem betroffenen Verarbeitungsschritt zu und macht zusammengehörige Ereignisse nachvollziehbar. | Der in der Prüfung ausgelöste Fehler lässt sich anhand der Diagnoseinformationen seiner Ursache und dem erwarteten Verarbeitungsschritt zuordnen. Bei HTTP-Aufrufen lassen sich die zugehörigen Ereignisse über die Request-ID verfolgen. Der Meldungsstatus unterscheidet einen technischen Ausfall von einer erfolgreichen Suche ohne Treffer. |

## Kompatibilität

| Szenario | Stimulus | Reaktion | Reaktionsmaß |
|---|---|---|---|
| <a id="kom-01-zusätzliche-zielplattform-betreiben"></a>**KOM-01 Zusätzliche Zielplattform betreiben** | Der reguläre Ablauf wird auf einer zusätzlichen Zielplattform eingerichtet. | Die fachliche Verarbeitung läuft unverändert. Plattformspezifische Netzwerkadressen, Pfade und Startschritte werden dokumentiert. [Verteilungssicht](7-verteilungssicht.md) | Image-Build, Dienststart, Import eines kleinen Korpus und eine RAG-Anfrage sind auf der Zielplattform erfolgreich. Die konkrete Modellantwort darf hardwarebedingt abweichen. |

## Kosteneffizienz

| Szenario | Stimulus | Reaktion | Reaktionsmaß |
|---|---|---|---|
| <a id="kos-01-varianten-lokal-vergleichen"></a>**KOS-01 Varianten lokal vergleichen** | Der Experimentator importiert auf der vorhandenen Referenzhardware einen kleinen Korpus und vergleicht zwei Retrievalvarianten mit anschließender Antwortgenerierung. | Import, Retrieval und Antwortgenerierung laufen lokal. | Beide Varianten liefern Ergebnisse. Die Lizenzen der benötigten Modelle und Bibliotheken erlauben die vorgesehene Nutzung. Für den Versuch fallen 0 Euro an Lizenz-, Abonnement- oder nutzungsabhängigen Gebühren an. |
| <a id="kos-02-rechenaufwand-bei-der-importwiederaufnahme-begrenzen"></a>**KOS-02 Rechenaufwand bei der Importwiederaufnahme begrenzen** | Ein Dokumentimport bricht ab, nachdem ein Teil des Bestands gespeichert wurde. | Der Import meldet einen Wiedereinstiegspunkt. Bestätigte Chunks bleiben erhalten. Die Wiederaufnahme mit derselben Eingabe und Konfiguration vervollständigt den Bestand und bereinigt überzählige Chunks. | Bei der Wiederaufnahme fallen für bereits bestätigte Chunks keine erneuten Modellaufrufe an. Nach dem Abschluss stimmen Chunk-IDs und Chunktexte im betroffenen Set mit dem Ergebnis eines vollständigen Imports überein. |

## Beobachtbarkeit

| Szenario | Stimulus | Reaktion | Reaktionsmaß |
|---|---|---|---|
| <a id="beo-01-erfolgreiche-anfrage-verfolgen"></a>**BEO-01 Erfolgreiche Anfrage verfolgen** | Eine Anfrage an `/process` mit bekannter ID, aktiviertem Reranking und vorab festgelegter Ollama-Adresse führt erfolgreich zu einer Antwort. Die Vektorsuche liefert drei gültige Treffer. Das Reranking wählt davon zwei aus. | Die Diagnose erfasst die Aufrufe, die Zwischenergebnisse und den Abschluss der Anfrage. | Über die ID sind Ollama-Embedding, Vektorsuche, Reranking und Ollama-Generierung in dieser Reihenfolge sichtbar. Für jeden Aufruf und die gesamte RAG-Anfrage ist eine nicht negative Dauer mit eindeutiger Einheit verfügbar. Die Diagnose zeigt ein erfolgreich erzeugtes Embedding, drei gültige Suchtreffer und zwei nach dem Reranking ausgewählte Treffer. |
| <a id="beo-02-anfrage-ohne-kontext-verfolgen"></a>**BEO-02 Anfrage ohne Kontext verfolgen** | Bei einer Anfrage an `/process` mit bekannter ID und vorab festgelegter Ollama-Adresse liefert die Vektorsuche keine Treffer. | Die Diagnose erfasst die Aufrufe, das leere Suchergebnis und den Abschluss der Anfrage. | Die Diagnose zeigt Embedding und Vektorsuche mit ihren Dauern sowie die Gesamtdauer der Anfrage. Als Zwischenergebnis sind null Suchtreffer sichtbar. Die Aufrufliste enthält weder Reranking noch Generierung. |
| <a id="beo-03-fehler-und-wiederholungen-verfolgen"></a>**BEO-03 Fehler und Wiederholungen verfolgen** | Bei einer Anfrage an `/process` mit bekannter ID und vorab festgelegter Ollama-Adresse wird das Embedding erfolgreich erzeugt. Der erste Vektorsuchaufruf und seine Wiederholung laufen kontrolliert in ein Timeout. | Die Diagnose erfasst das verfügbare Zwischenergebnis, jeden Suchversuch und den fehlgeschlagenen Abschluss der Anfrage. | Die Diagnose zeigt das erfolgreich erzeugte Embedding. Beide Suchversuche sind derselben Anfrage zugeordnet und einzeln in Reihenfolge, Dauer und Ergebnis erkennbar. Jeder Timeout hat eine zugeordnete Fehlermeldung. Die Gesamtdauer und der Fehlerstatus der RAG-Anfrage sind verfügbar. |

In allen drei Szenarien lassen sich Aufrufreihenfolge, Laufzeiten, Zwischenergebnisse und gegebenenfalls Fehler anhand der ID im Diagnosewerkzeug prüfen. Das Werkzeug bezieht die Daten aus dem Monitoring und wertet dafür keine fachlichen API-Antworten aus. Ob dort dieselben Werte für fachliche Zwecke ausgegeben werden, ist für die Prüfung unerheblich.
