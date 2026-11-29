<!--

purpose: "Kompakte Zusammenfassung der prägenden Architekturentscheidungen mit Bezug zu Zielen und Randbedingungen."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Diese Anweisungen gelten für das gesamte Kapitel 4 und bleiben im HTML-Kommentar."
  - "Grundlegende Lösungsansätze wie den groben Systemzuschnitt und die Ansätze zur Erreichung der wichtigsten Qualitätsziele beschreiben."
  - "Pro Ansatz knapp erläutern, was gewählt wurde und warum. Die Begründung auf Projektziele, Qualitätsziele oder maßgebliche Randbedingungen beziehen."
  - "Für Schnittstellendetails, Abläufe und Konfigurationswerte auf die Bausteinsicht (5), Laufzeitsicht (6), Verteilungssicht (7) oder Querschnittskonzepte (8) verweisen."
  - "Gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen. Datierte Nachträge, Änderungshistorie, Prüfnachweise und Ausrollstände ausschließlich in ../changelog.md pflegen."

-->

# 4 Lösungsstrategie – Römer-RAG

Die Strategie richtet sich an den [Qualitätszielen aus Kapitel 1](1-einfuehrung-und-ziele.md#12-qualitätsziele) aus.

## Verantwortlichkeiten und Abhängigkeiten

Der Dienstschnitt orientiert sich an Domain-Driven Design (DDD) und folgt den fachlichen Zuständigkeiten. Nach dem Prinzip der **Single Responsibility** liegt jede Regel bei dem Baustein, der für sie verantwortlich ist. Das unterstützt die **Erweiterbarkeit**, weil Änderungen lokal bleiben können. [Bausteinsicht](5-bausteinsicht.md#52-ebene-1--whitebox)

**Separation of Concerns** gilt zwischen Diensten und innerhalb der Bausteine. Belange, die sich unabhängig voneinander ändern, werden getrennt und über klar definierte Schnittstellen verbunden. Das gilt auch für neue Funktionen und Strategien, etwa wenn ein Verarbeitungsschritt unabhängig von seiner Orchestrierung oder seinem Daten- und Modellzugriff geändert werden soll. Die Übersetzung interner Fehler an der HTTP-Grenze ist ein Anwendungsbeispiel. [Importkonzept](8-4-importkonzept.md#841-ziel-und-leitentscheidung) · [Fehlerkonzept](8-3-error-handling.md#831-ziele-und-verantwortlichkeiten)

HTTP-Handler übersetzen HTTP-Anfragen in Aufrufe fachlicher Operationen und deren Ergebnisse in HTTP-Antworten. Die zuständigen Persistenz- und Provideradapter übersetzen zwischen ihren jeweiligen Formaten und den von ihren Aufrufern erwarteten Datenformaten. So bleiben Änderungen an Transport-, Speicher- und Providerformaten auf die jeweilige Schnittstelle begrenzt. [Bausteinsicht](5-bausteinsicht.md#53-ebene-2--zentrale-bausteine)

Schnittstellen bieten optionale Modi und Rückgabewerte an, wenn konkrete Aufrufer im aktiven Projekt sie auswählen oder verwenden. Das hält die Schnittstellen überschaubar und erleichtert Änderungen, weil die Abhängigkeiten nachvollziehbar bleiben.

## Vergleichbare Experimente

Austauschbare Importstrategien, wiederverwendbare Zwischenartefakte und getrennte Embedding-Sets unterstützen die **Erweiterbarkeit**, weil bestehende Varianten für Vergleiche verfügbar bleiben. Zustandslose Evaluationsendpunkte nutzen dieselben Providerfunktionen wie der reguläre RAG-Ablauf und erlauben es, einzelne Schritte gezielt zu variieren und zu wiederholen. [Importkonzept](8-4-importkonzept.md#841-ziel-und-leitentscheidung) · [Embedding-Sets](8-2-embedding-sets.md#pflege-und-aussagekraft)

## Testbarkeit

Containerfreie Unit- und Schnittstellentests prüfen Änderungen an Experimenten schnell. Isolierte Integrationstests prüfen das Zusammenspiel der betroffenen Dienste mit eigenen Testdaten. [Testkonzept](8-1-testkonzept.md#teststufen-und-ausführung)

## Plattformkompatibilität

Containerisierte Dienste und konfigurierbare Dienstadressen halten plattformabhängige Anpassungen möglichst in der Bereitstellung. Der Betrieb auf weiteren Plattformen ist gesondert nachzuweisen. [Verteilungssicht](7-verteilungssicht.md#73-ports-und-netzwerkgrenzen)
