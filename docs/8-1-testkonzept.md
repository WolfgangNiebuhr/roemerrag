<!--

purpose: "Systemübergreifende Teststrategie mit Teststufen, Isolation und Abdeckung wichtiger Schnittstellenvorgaben."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Je Teststufe erläutern, was sie prüft, welche Abhängigkeiten sie braucht und wie Testdaten und Betriebsdaten getrennt werden. Stabile Aufrufoptionen und Testdateien dürfen als Referenz zu den Prüfvorgaben stehen."
  - "Qualitätsanforderungen und ihre Erfolgskriterien in Kapitel 10 pflegen. Testtopologie steht in Kapitel 7, konkrete Prüfergebnisse im Changelog."
  - "Testorganisation, Teststufen, Ausführung und Nachweisführung beschreiben. Fachliche Abnahmebeispiele in requirements und architekturrelevante Erfolgskriterien in Kapitel 10 pflegen. Konkrete Prüffälle stehen bei den Tests und ihren Prüfanleitungen."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# Testkonzept für den Podman-Betrieb

Dieses Kapitel legt fest, welche Prüfungen Import, Datenhaltung, Schnittstellen und das Zusammenspiel der Dienste absichern müssen. Die [Bausteinsicht](5-0-bausteinsicht.md) beschreibt die Komponenten, die [Laufzeitsicht](6-laufzeitsicht.md) ihre Aufrufe und Ollama-Netzwerkgrenzen.

## Teststufen und Ausführung

| Stufe | Prüfumfang | Voraussetzungen |
|---|---|---|
| Unit- und Schnittstellentests | Chunking, Ein- und Ausgaben der Adapter, Fehlerpfade und Ablauf mit Testdoubles | Python |
| Podman-Standardintegration | Image-Build, PostgreSQL/pgvector, Vector-API, Importfehler und Backup-Wiederherstellung | Gestartete Podman-Machine |
| Optionale Integration | RAG-HTTP, Reranker-Modellwahl und echte Ollama-Embeddings beziehungsweise Keyword-Anreicherung | Dienste und Modelle gemäß gewählter Testgruppe |
| Ende zu Ende | Kleinkorpus, Retrieval, Generierung und Evaluation mit echten Modellen | RAG-Testcontainer und Host-Ollama, für Reranking zusätzlich der Reranker |
| Monitoring-Regression | Sichtbarkeit von Anfrageverläufen und Fehlern im Monitoring | Vorhandener Monitoring-Pod, Chromium-Browser und Grafana-Zugang. [Expliziter Testaufruf](../README.md#monitoring-regressionstest-ausführen) |

### Vorabprüfung für Integrationsläufe

Vor dem Lauf die Voraussetzungen der ausgewählten Testgruppen prüfen.

- **Containerbasierte Gruppen:** Mit `podman info` aus derselben Ausführungsumgebung prüfen, ob Podman erreichbar ist. Die Test-Fixture startet die isolierten Testdienste und wartet auf deren Bereitschaft.
- **Gruppen mit Host-Ollama:** Prüfen, ob der konfigurierte Ollama-Endpunkt antwortet und die benötigten Modelle verfügbar sind. Für RAG-Ende-zu-Ende-Läufe zusätzlich die Erreichbarkeit aus dem Container prüfen.
- **Monitoring-Regression:** Prüfen, ob Grafana und die Tempo-Datenquelle im vorhandenen Monitoring-Pod bereit sind und sich das Dashboard mit dem vorgesehenen Grafana-Zugang öffnen lässt.

Die Tests werden aus dem Projektstamm gestartet. Aufrufe, Testoptionen und Modellvoraussetzungen stehen in der [Projekt-README](../README.md#automatisierte-tests-unit-und-podman-integration).

## Isolierter Testbetrieb

Containerbasierte Tests verwenden pro Sitzung einen isolierten Pod mit eigener Datenbank und eigenem Volume. Container-, Image- und Datenkennungen enthalten eine eindeutige Test-ID. Die Fixture entfernt ihre Ressourcen am Ende, außer bei `--keep-podman`. Manuell genutzte Volumes und Bestandsdaten bleiben dem Testlauf entzogen. Die [Verteilungssicht](7-verteilungssicht.md) beschreibt die Testtopologie.

Podman vergibt dynamische Hostports für die APIs. Die Fixture liest sie am Infrastrukturcontainer aus. PostgreSQL benötigt keinen Hostport. Die RAG-API verwendet innerhalb des Test-Pods `VECTOR_API_URL=http://127.0.0.1:5500/search`. `tests/unit/test_podman_stack_config.py` prüft diese Konfiguration containerfrei. Die Fixture gibt bei Startproblemen Containerstatus und Logs aus.

Ollama ist ein externer, mit dem regulären Betrieb geteilter Host-Dienst. Der eigenständige Embedding-Test benötigt weder Pod noch Testvolume. Für RAG-E2E muss der Modellserver vom Host und aus dem Container erreichbar sein. Die Fixture prüft die benötigten Modelle und berücksichtigt `OLLAMA_HOST_URL` und `OLLAMA_CONTAINER_URL`. Die automatische Ermittlung und ihre WSL-Gateway-, Cache- und Fehlerpfade prüft `tests/unit/test_ollama_endpoint.py`.

Der separat aufgerufene Monitoring-Regressionstest verwendet einen eigenen RAG-Testcontainer mit kontrollierten HTTP-Upstreams und ein temporäres Browserprofil. Er liest Dashboard und Traces über den vorhandenen Monitoring-Pod. Seine eigenen Traces bleiben nach dem Test gemäß der konfigurierten Aufbewahrungsdauer verfügbar.

## Abnahme von Querschnittsverträgen

Bei Änderungen an einer bausteinübergreifenden Vorgabe und bei der Rekonstruktion betroffener Bausteine ist der Prüfumfang vor der Umsetzung aus dem zuständigen Soll-Kapitel abzuleiten. Für jede Vorgabe muss der Abnahmenachweis erkennen lassen, **welcher Baustein über welchen regulären Einstieg** geprüft wird, welche Konfiguration oder Betriebsvariante gilt und welche Wirkung an der zuständigen Grenze zu beobachten ist. Dazu gehören die betroffenen Aufrufer und Ausgaben sowie vereinbarte Seiteneffekte oder deren Ausbleiben.

- **Geltungsbereich abdecken.** Jeder betroffene Baustein und jeder Einstieg, für den der Vertrag eine eigene beobachtbare Garantie zusichert, muss im Nachweis enthalten sein. Gemeinsame Fälle können parametrisiert werden. Relevante Varianten und Ausnahmen, etwa unterschiedliche Startpfade, Konfigurationen oder Abhängigkeiten, sind durch passende Fälle abzudecken. Bei einer systemweiten Zusicherung müssen auch Nebenpfade wie Verwaltungsendpunkte oder direkte Aufrufe einbezogen werden, soweit sie zum Vertrag gehören.
- **Garantien bei Umbauten erhalten.** Für zusammengeführte, ersetzte oder entfernte Implementierungen ist jede weiterhin geltende Garantie am künftig zuständigen Einstieg zu prüfen. Erfolgsfälle, kontrollierte Fehler und Grenzfälle müssen die jeweils zugesicherte Wirkung auslösen. Wenn der Vertrag den Umgang mit unterschiedlichen Ursachen festlegt, ist jede relevante Ursache gezielt auszulösen.
- **Die wirksame Grenze prüfen.** Unit-Tests sichern gemeinsame Regeln und kontrollierbare Fehlerursachen ab. Hängt eine Garantie von Startkonfiguration, Image-Build oder dem Zusammenspiel von Diensten ab, ist sie zusätzlich über den regulären Einstieg im isolierten Podman-Betrieb zu prüfen. Maßgeblich ist die Ausgabe oder Wirkung an der tatsächlich vorgesehenen Grenze, etwa die HTTP-Antwort beim Aufrufer, der gespeicherte Zustand, das Ereignis im Containerlog oder der Messwert an der vorgesehenen Abfrage.
- **Abdeckung nachweisen.** Der Prüfnachweis muss die ausgeführten Fälle mit ihrem Geltungsbereich und ihrer Teststufe nennen. Offene Fälle und fehlende Laufzeitnachweise sind auszuweisen. Historische Ergebnisse stehen im Changelog.

## Prüffälle ableiten

Fachliche Abnahmebeispiele stehen bei den [Anforderungen](../requirements/fachliche-anforderungen.md). Architekturbezogene Erfolgskriterien stehen bei den [Qualitätsszenarien](10-qualitaetsanforderungen.md). Bausteinspezifische Prüfungen leiten sich aus der [Bausteinsicht](5-0-bausteinsicht.md) und den zuständigen Querschnittskonzepten ab.

Automatisierte Fälle werden in `tests/unit` und `tests/podman` gepflegt. Die vorgesehenen bausteinspezifischen Prüfabläufe stehen bei [evaluate](5-3-6-evaluate.md#technische-abnahme-von-evaluate), [MLflow](5-3-7-mlflow.md#technische-abnahme-der-mlflow-anbindung) und [Monitoring](5-3-5-monitoring.md#betriebsabnahme-der-logsuche).

## Pytest-Konfiguration und temporäre Dateien

`tests/pytest.ini` verwendet `--import-mode=importlib`, damit gleichnamige Unit- und Integrationstestmodule getrennt geladen werden. Die Testverzeichnisse stehen für Helper-Imports im Suchpfad. Der Cache-Provider ist standardmäßig deaktiviert. Bei expliziter Aktivierung leitet die Konfiguration seinen Cache nach `<System-/Benutzer-Temp>/rag-pytest-cache` um.

Fixture-Tempbasispfade sind pro Lauf eindeutig und liegen außerhalb des Projekts. Die gemeinsame Konfiguration weist projektinterne `--basetemp`-Pfade und projektinterne System- oder Benutzer-Tempbereiche ab. `PYTEST_DEBUG_TEMPROOT` kann Fixtures nicht ins Projekt umleiten. `test_temporary_paths.py` prüft die Regeln auch mit Subprozessaufrufen aus Testunterverzeichnissen. Der Schutz setzt voraus, dass die Projekt-Konfiguration geladen wird. Chunking-Tests verwalten ihre eigenen temporären UTF-8-Dateien und räumen sie nach dem Test auf.

### Testimporte, Testdoubles und Patchziele

- **Statische Importe verwenden.** Testcode importiert Projektmodule über ihren regulären Paketpfad. Dynamisches Laden bleibt auf Fälle beschränkt, in denen eine Fixture ein Modul mit vorbereiteten Stubs isolieren muss. Statische Importe lassen sich in IntelliJ zur Definition verfolgen und verwenden dieselbe Modulidentität wie der reguläre Aufruf.
- **Am Verwendungsort patchen.** Entscheidend ist, wo der getestete Code den Namen nachschlägt. Bindet `rag.embedding` den Resolver über einen direkten Funktionsimport, lautet das Patchziel `monkeypatch.setattr("rag.embedding.resolve_ollama_base_url", resolver)`. Für einen Aufruf über `requests.post` lautet es `monkeypatch.setattr("requests.post", fake_post)`. Für importierte Namen, Re-Exporte und Providerfunktionen verwenden neue Tests vollqualifizierte, ausgeschriebene Pfade. Bei mehreren solchen Zielen steht jeder Pfad als eigenes Literal im Test. IntelliJ kann diese Pfade ohne Auswertung von Variablen oder f-Strings prüfen. Pytest überprüft mit dem Standard `raising=True`, ob das Ziel existiert.
- **Dynamisch geladene Module über ihr Wörterbuch patchen.** Bei einem absichtlich isoliert geladenen Modul verwendet die Fixture etwa `monkeypatch.setitem(vars(vector_module.vector_business), "ensure_db_pool", initialize)`. Die Fixture erhält dadurch genau die Modulinstanz, mit der der Test arbeitet. Der Schlüssel muss ein bekanntes Attribut dieses Moduls sein. `setitem()` kann auch neue Schlüssel anlegen und eignet sich deshalb nur für bewusst gewählte Ziele.
- **Änderungen an Testzustand begrenzen.** Pytest stellt Änderungen mit `monkeypatch` beim Fixture-Abbau wieder her. Wenn ein bekanntes Objektattribut direkt gesetzt wird, etwa `logger.handlers`, sichert die Fixture den ursprünglichen Wert und stellt ihn nach `yield` in `finally` wieder her. So bleiben Tests auch bei einem Fehlschlag unabhängig voneinander.
- **Nachweis an der betroffenen Grenze führen.** Das Testdouble soll den Aufruf am vorgesehenen Einstieg beobachtbar machen. Bei einer Validierungsprüfung lässt sich beispielsweise mit `assert_not_called()` zeigen, dass der Provider oder die Datenbank vor der Ablehnung unberührt bleibt. Bei Änderungen an Patchzielen wird der betroffene Test ausgeführt, damit ein korrekt auflösbarer Pfad auch nachweislich an der wirksamen Stelle greift.

Für neue und geänderte Testdateien prüft die IntelliJ-Dateianalyse die Referenzen. Bei einem Fehlalarm zuerst die Namensbindung am Aufruf nachvollziehen und den Import, Patchpfad oder Attributzugriff eindeutig formulieren. Bei einer Fehlmeldung zu einem eingebauten Typ kann etwa `builtins.int` die Referenz explizit machen und dieselbe Typprüfung erhalten. Referenzinspektionen bleiben aktiv. Eine Korrektur der statischen Auflösung erhält Testdaten, Assertions und die geprüfte Grenze.

<a id="offene-testziele"></a>

## Qualitätsprüfungen mit Referenzkorpus

Qualitätsläufe mit echten Modellen verwenden einen versionierten, fachlich annotierten Referenzkorpus zur römischen Geschichte. Sie bewerten Retrieval und Reranking anhand der referenzierten Passagen und Antworten anhand fachlicher Kriterien. Für jeden Lauf sind Korpusversion und Versuchsparameter nachvollziehbar festzuhalten.

GPU-Prüfungen benötigen passende Hardware und laufen in einer eigenen Testgruppe.
