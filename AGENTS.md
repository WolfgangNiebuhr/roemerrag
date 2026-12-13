# Projektbeschreibung

- Das Projekt ist ein RAG-System zur Evaluierung verschiedenster Parameter und Strategien. Als Beispieldaten werden Texte zu römischer Geschichte verwendet
- Eine Architekturbeschreibung nach arc42 liegt im Verzeichnis docs
- Der Katalog für fachliche und betriebliche Anforderungen steht in [ANFORDERUNGEN.md](ANFORDERUNGEN.md) im Projektstamm. Das Verzeichnis `docs/` ist der arc42-Dokumentation vorbehalten.

# Out-of-Scope
- Alle Verzeichnisse namens `k8s` sind historische Referenzen.
  Bei Suche, Analyse und Änderungen ausschließen.
- Das Verzeichnis namens `archive` enthält nicht mehr benutzte Module.
    Bei Suche, Analyse und Änderungen ausschließen
- Kubernetes-spezifische Aussagen in der Dokumentation sind für
  den aktuellen Podman-Betrieb nicht maßgeblich.

# Entwicklung
- Umgebung: Windows, PowerShell, Podman, Ollama
- Programmiersprache: Python
- Befehle aus dem Projektstamm ausführen.
- Setup und Startbefehle stehen in README.md.

## Architektur prüfen und weiterentwickeln

- Bei einer Rekonstruktion sowie bei Änderungen am fachlichen oder betrieblichen Verhalten die betroffenen Anforderungs-IDs und ihre Abnahmekriterien aus [ANFORDERUNGEN.md](ANFORDERUNGEN.md) ermitteln. Die IDs den betroffenen Soll-Vorgaben und regulären Prüfeinstiegen zuordnen und im Abnahmenachweis angeben. Bestehende IDs bei redaktionellen Änderungen erhalten.
- Bestätigte fachliche und betriebliche Anforderungen als Ausgangspunkt für Architekturentscheidungen, Schnittstellen und Prüfungen verwenden. Nachgelagerte Beschreibungen verweisen zur Begründung auf die Anforderungs-IDs. Bei einer Bestandsaufnahme aus Implementierung, Architektur oder Tests erschlossene Anforderungen als Entwurf zur fachlichen Bestätigung kennzeichnen.
- Bei Änderungen und Erweiterungen die betroffenen Vorgaben der Soll-Architektur und die tatsächlichen Einstiegspunkte, Aufrufer und Datenflüsse prüfen. Dabei auch Abweichungen der bestehenden Umsetzung erkennen und benennen, soweit sie für den Auftrag relevant sind.
- Bei Änderungen an Zuständigkeiten, Schnittstellen oder persistenten Daten vor der Umsetzung ein konkretes Abnahmebeispiel festhalten. Dazu die maßgebliche Soll-Vorgabe, den regulären Einstieg und seine Aufrufer, das erwartete Verhalten und den vorgesehenen Nachweis benennen.
- Diese Abnahme auch bei Änderungen an Querschnittsverträgen und bei der Rekonstruktion betroffener Bausteine vorsehen. Für jede gemeinsame Vorgabe die betroffenen Bausteine, regulären Einstiegspunkte, relevanten Betriebsvarianten und die dort beobachtbare Wirkung festhalten. Den im Soll vorgesehenen gemeinsamen Mechanismus an diesen Einstiegen einbinden. Wenn das Soll eine gemeinsame Zuständigkeit vorgibt, sie bei der Rekonstruktion vor den dienstspezifischen Varianten umsetzen.
- Vor dem Zusammenführen, Ersetzen oder Entfernen einer Implementierung die betroffenen Soll-Garantien und die von Aufrufern genutzten Wirkungen erfassen. Für jede weiterhin geltende Garantie festhalten, wo sie künftig erfüllt und mit welchem regulären Erfolgs-, Fehler- oder Grenzfall sie belegt wird.
- Offene Entscheidungen mit Auswirkungen auf Schema, Schnittstellen oder Bedienung vor der Umsetzung anhand eines konkreten Ablaufs mit dem Nutzer klären.
- Änderungen und Erweiterungen im Rahmen der geltenden Architektur umsetzen. Wenn eine Lösung die Soll-Architektur ändern würde, zuerst die betroffene Vorgabe, die vorgeschlagene Änderung und ihre wesentlichen Auswirkungen erläutern und vor der Umsetzung die ausdrückliche Bestätigung des Nutzers einholen. Dazu zählen etwa Änderungen an Bausteinzuständigkeiten, Abhängigkeiten oder grundlegenden Schnittstellen- und Datenregeln.
- Bei neuen oder geänderten Bausteinen und Schnittstellen klären, wie sie im regulären Ablauf genutzt werden, wo Zuständigkeiten liegen und welche Auswirkungen sich für bestehende Aufrufer und Daten ergeben. Bestätigte Architekturänderungen im selben changeset in den zuständigen arc42-Kapiteln dokumentieren.
- Geändertes Verhalten und relevante Grenzfälle möglichst über die regulären Einstiegspunkte prüfen. Dazu das [Testkonzept](docs/8-1-testkonzept.md) und die Regeln unter „Tests“ heranziehen.
- Bei Querschnittsverträgen den belegten Geltungsbereich im Abschluss angeben. Offene Pfade sowie fehlende oder ausschließlich mit Testdoubles erbrachte Laufzeitnachweise kenntlich machen. Die [Querschnittsabnahme](docs/8-1-testkonzept.md#abnahme-von-querschnittsverträgen) bestimmt den Prüfumfang.

## Bearbeitung von Markdown-Dateien

- Lies Markdown-Dateien vor ihrer Bearbeitung im Quelltext.
- Beachte HTML-Kommentare mit der Kennzeichnung
  agent_instructions als dateispezifische Anweisungen.
- Berücksichtige den angegebenen Geltungsbereich.
- Erhalte Agentenanweisungen unverändert, sofern
  keine explizite Änderung beauftragt wurde.
- Übertrage Agentenanweisungen nicht in den sichtbaren
  Dokumentinhalt.
- Melde widersprüchliche Anweisungen.

# Git
- Vom Agenten neu angelegte Projektdateien mit `git add -- <Dateipfad>`
  zur Versionsverwaltung vormerken.
- Durch `.gitignore` ausgeschlossene Dateien nicht hinzufügen.
- Nur die im Rahmen der Aufgabe neu angelegten Dateien gezielt vormerken;
  kein pauschales `git add .` verwenden.
- Commits nur auf ausdrückliche Anweisung erstellen.

# Tests
- Testkonzept: docs/8-1-testkonzept.md.
- Neue Tests und zusätzliche Testfälle dürfen ergänzt werden. Vor inhaltlichen Änderungen an bestehenden Tests, etwa an Prüffällen, Testdaten oder erwarteten Ergebnissen, die ausdrückliche Bestätigung des Nutzers einholen.
- Bei bereits bestätigten strukturellen Schnittstellenanpassungen dürfen bestehende Tests im dafür erforderlichen Umfang mit angepasst werden. Weitergehende Änderungen an fachlichen Erwartungen brauchen eine eigene Bestätigung.
- Containerfreie Unit-Tests: tests/unit.
- Integrationstests mit Podman und externen Diensten: tests/podman.
- Nur containerfreie Unit-Tests:
  `python -m pytest -c tests/pytest.ini tests/unit`
- Standardintegration mit PostgreSQL/pgvector und Vector-API:
  `python -m pytest -c tests/pytest.ini tests/podman`
- RAG- und Reranker-Integration zusätzlich aktivieren:
  `python -m pytest -c tests/pytest.ini tests/podman --include-rag --include-reranker`
- Ollama-Embedding-Integration aktivieren (Ollama auf `localhost:11434`):
  `python -m pytest -c tests/pytest.ini tests/podman --include-ollama`
- Unit- und alle optionalen Integrationstests:
  `python -m pytest -c tests/pytest.ini tests --all`
- Containerfreie Tests aus der gesamten Testsuite:
  `python -m pytest -c tests/pytest.ini tests --no-podman`
- Podman-Testressourcen zur Fehlersuche behalten:
  `python -m pytest -c tests/pytest.ini tests --all --keep-podman`
- `--all` aktiviert alle optionalen Testgruppen und benötigt deren
  Voraussetzungen gemäß README.md.
- Voraussetzungen und Optionen für RAG, Reranker und Ollama:
  siehe README.md.
- Je nach Änderung die betroffenen Teststufen ausführen.
  Nicht ausgeführte Prüfungen und deren Gründe im Abschluss nennen.
- Integrationstests dürfen nur eigene Testressourcen verwenden;
  bestehende Datenbestände und manuell genutzte Volumes erhalten.

# Dokumentation
- Architekturrelevante Dokumentation nach arc42 unter `docs` pflegen. Bei Architekturänderungen [docs/README.md](docs/README.md) heranziehen, um die Änderung dem zuständigen arc42-Kapitel zuzuordnen.
- README.md auf Anleitungen und aktuelle Verhaltensbeschreibungen beschränken; dort keine Änderungsprotokolle oder historischen Prüfnachweise ergänzen.
- Änderungs- und Prüfnachweise in changelog.md pflegen. Neueste Datumsgruppen zuerst; innerhalb desselben Tages neue Einträge vor älteren einfügen. Die Frontmatter-Vorgaben in changelog.md beachten.
- Ändert sich beschriebenes Verhalten, Setup, eine Schnittstelle oder die Architektur, die jeweils betroffene Dokumentation aktualisieren.
