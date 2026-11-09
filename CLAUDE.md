# Projektgedächtnis: Nachtragserfassung GA (Bachelorarbeit, Siemens AG)

Teilautomatisierte Nachtragserfassung in BIM-gestützten Projekten der
Gebäudeautomation: pyRevit-Erweiterung „Nachtragsmodus“ (`pyrevit/`) plus
Dynamo-Skripte für die Auswertung (`dynamo/`).

## Stand

- Stufe 1 des Nachtragsmodus ist umgesetzt. In Revit läuft: Dialog,
  Eingabeprüfung, Speichern, Button zeigt „Nachtrag 2 aktiv“.
- Die Testfälle T1–T9 (`pyrevit/TESTANLEITUNG.md`) sind **noch nicht
  durchgeführt**. Insbesondere die automatische Kennzeichnung beim Platzieren
  (T2) ist in Revit unbestätigt.
- Stufe 2 (Entfallen markieren, Bauteil zuordnen, Nachtrag anzeigen) erst
  nach ausdrücklicher Freigabe von Stufe 1.

## Offene Konzepterweiterungen (vom Nutzer gefordert)

- **Masterposition und Unterposition** ins Konzept aufnehmen.
- **Eventualposition** ins Konzept aufnehmen.
- **SAP-Anbindung** (Frage des Betreuers): Kann die Auswertungsliste
  (Bauteile und Mengen je Nachtrag) direkt an SAP übertragen bzw. mit SAP
  synchronisiert werden, ggf. über einen Zwischenagenten? Erst Konzept,
  noch nicht programmieren.

## Festgelegte Entscheidungen

- Begriff „Planungsteam“ verwenden, nie „Planer“ (steht intern für externe
  Büros).
- Aktiver Nachtrag: pro Benutzer lokal (pyRevit-Benutzerkonfiguration), an
  die Projektdatei gebunden; bleibt nach Revit-Neustart aktiv (Variante A).
- Modus aus: „kein Nachtrag“ darf leer oder 0 sein. Regel für alle
  Auswertungen: `NT_Nachtragsnummer > 0` = gehört zu einem Nachtrag.
- Ein-Personen-Betrieb; Tests in einer lokalen Projektdatei. T10
  (Teambetrieb) entfällt. ACC-Projekt existiert ebenfalls.
- Parameter aus `shared_parameters/GA_Nachtrag_SharedParameters_v2.txt`,
  GUIDs nicht ändern. `NT_Vertragsstand`, `NT_Art`, `NT_Nachtrags_LN`
  schreibt nur Dynamo.

## Technische Lehren (Revit 2026, pyRevit 6.5.5, IronPython 2.7.12)

- `json.dumps` scheitert in IronPython 2.7 an Umlauten. Texte selbst als
  ASCII-JSON erzeugen (siehe `eingabe.kodiere_nachtraege`).
- WPF-Typen (`System.Windows…`) nicht ohne passende `clr.AddReference`
  importieren; besser ganz vermeiden oder erst bei Bedarf laden.
- Unit-Tests laufen mit CPython 3 und finden IronPython-Fehler nicht.
  Änderungen an Revit-Code vorsichtig und mit Rückfallebene bauen.
- Auslieferung an den Nutzer als ZIP des Ordners `pyrevit/`. Der Nutzer
  entpackt nach `…\Desktop\PyRevit\GA_Nachtrag_pyRevit\` und klickt Reload.

## Arbeitsweise mit dem Nutzer

- Antworten auf Deutsch, einfach erklärt, Schritt für Schritt.
- Bei Unklarheiten nachfragen statt raten.
