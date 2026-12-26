<!--

purpose: "Statische Zerlegung des Systems in Bausteine mit Verantwortlichkeiten, Schnittstellen und Abhängigkeiten."
agent_instructions:
  - Dies ist Teil einer  Architekturdokumentation nach Arc42
  - "Das Gesamtsystem auf der obersten Ebene als Whitebox zeigen und seine Bausteine als Blackboxes mit Zweck, Verantwortung und relevanten Schnittstellen erklären. Nur wichtige Bausteine auf weiteren Ebenen verfeinern und auf die Implementierung verweisen."
  - "Interne statische Beziehungen hier pflegen und für externe Systemgrenzen (3), zeitliche Interaktionen (6) und Infrastrukturzuordnung (7) auf die jeweiligen Sichten verweisen."
  - "Bausteine, Verantwortlichkeiten, Abhängigkeiten und Schnittstellen als Soll beschreiben. Implementierungsverweise dienen der Orientierung. Umsetzungsberichte und offene Umstellungspunkte gehören nicht in diese Sicht."
  - "Weiterhin gültige Änderungen direkt in den fachlich passenden Abschnitt einarbeiten und überholte Aussagen ersetzen."
  - "Keine datierten Nachträge, Änderungshistorie, Prüfergebnisse oder Ausrollstände in dieses Kapitel aufnehmen. Diese ausschließlich in ../changelog.md dokumentieren."

-->

# 5.3 Ebene 2 – zentrale Bausteine

[Übersicht der Bausteinsicht](5-0-bausteinsicht.md)

## Unterkapitel

- [5.3.1 Dokumentimport](5-3-1-dokumentimport.md)
- [5.3.2 RAG-API](5-3-2-rag-api.md)
- [5.3.3 Vector-API und Datenhaltung](5-3-3-vector-api-und-datenhaltung.md)
- [5.3.4 Ollama und Reranker](5-3-4-ollama-und-reranker.md)
- [5.3.5 Monitoring](5-3-5-monitoring.md)
- [5.3.6 evaluate](5-3-6-evaluate.md)
- [5.3.7 MLflow](5-3-7-mlflow.md)
- [5.3.8 Image-Build](5-3-8-image-build.md)
