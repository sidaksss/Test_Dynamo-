# -*- coding: utf-8 -*-
"""Dynamo Python Script node: LV-Nummer aus Datenbank-CSV zuweisen (v3, ohne KI).

Je Bauteil der gewaehlten Kategorien:
  1. 'Modell' in Spalte 1 der Datenbank suchen
  2. ohne Treffer: 'GERAETEBEZEICHNUNG' in Spalte 1 suchen
  Vergleich ohne Leerzeichen und ohne Gross-/Kleinschreibung.
  Passen Modell und Geraetebezeichnung auf UNTERSCHIEDLICHE LV-Nummern -> nichts schreiben, melden.
  Steht ein Wert in der Datenbank mehrfach mit unterschiedlichen LV-Nummern -> nichts schreiben, melden.
  LV_Nummer schon gefuellt -> nie ueberschreiben; weicht sie von der Datenbank ab -> melden.

Inputs:  IN[0] Datenbank-CSV (Spalte 1 = Typ/Modell/Geraetebezeichnung, Spalte 2 = LV-Nummer)
         IN[1] Testlauf (True = nichts schreiben, nur Ergebnis zeigen; Standard True)
         IN[2] Name des Parameters Geraetebezeichnung (leer = 'GERÄTEBEZEICHNUNG';
               Schreibweise mit Ae/Ä, Leerzeichen, _ und Gross/Klein egal)
         IN[3] Name des Zielparameters (leer = 'LV_Nummer')
Output:  Zusammenfassung; Dateien im Ordner LV_Zuordnung_v3_<Zeit> auf dem Desktop.

Status: nur mit simulierten Daten getestet. Test in echtem Revit steht aus.
Kompatibel mit CPython3 und PythonNet3 (keine f-Strings)."""

import datetime
import io
import os
import re

import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitServices')
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
import System
from Autodesk.Revit.DB import (BuiltInParameter, CategoryType,
	FilteredElementCollector, StorageType)
from RevitServices.Persistence import DocumentManager
from RevitServices.Transactions import TransactionManager
from System.Drawing import Point, Size
from System.Windows.Forms import (Button, CheckedListBox, DialogResult,
	DockStyle, Form, FormStartPosition, Label, Panel)

doc = DocumentManager.Instance.CurrentDBDocument


def text_input(value):
	return '' if value is None else str(value).strip()


DB_PATH = text_input(IN[0])
TEST_RUN = IN[1] is not False  # nur ein ausdrueckliches False schreibt
DEVICE_PARAM = text_input(IN[2]) or 'GERÄTEBEZEICHNUNG'
TARGET = text_input(IN[3]) or 'LV_Nummer'


# --- Vergleich ----------------------------------------------------------------

def norm_value(text):
	"""Ohne Leerzeichen, Gross-/Kleinschreibung egal."""
	return re.sub(r'\s+', '', text or '').upper()


def norm_name(text):
	"""Parameternamen tolerant vergleichen: Ae/Ä, Leerzeichen, _ und - egal."""
	t = (text or '').upper()
	for a, b in ((u'Ä', 'AE'), (u'Ö', 'OE'), (u'Ü', 'UE'), (u'ß', 'SS')):
		t = t.replace(a, b)
	return re.sub(r'[^0-9A-Z]', '', t)


# --- Datenbank ------------------------------------------------------------------

def read_lines(path):
	for encoding in ('utf-8-sig', 'cp1252'):
		try:
			with io.open(path, 'r', encoding=encoding) as f:
				return f.read().splitlines()
		except UnicodeDecodeError:
			continue
	return []


def read_database(path):
	"""Gibt (mapping, konflikte, unlesbar) zurueck. ';', Tab oder ',' als Trennzeichen,
	mit oder ohne Kopfzeile, Anfuehrungszeichen werden ignoriert."""
	mapping = {}
	conflicts = {}
	invalid = []
	for number, line in enumerate(read_lines(path), 1):
		cleaned = line.replace('"', '').strip().strip(';,\t ')
		if not cleaned:
			continue
		parts = re.split(r'[;\t]', cleaned)
		if len(parts) < 2:
			parts = cleaned.split(',')
		key = norm_value(parts[0])
		lv = parts[1].strip() if len(parts) > 1 else ''
		if number == 1 and key in ('TYP', 'TYPE', 'MODELL', 'MODEL', 'GERAETEBEZEICHNUNG', u'GERÄTEBEZEICHNUNG', 'SCHLUESSEL'):
			continue
		if not key or not lv:
			invalid.append(number)
			continue
		if key in mapping and mapping[key] != lv:
			conflicts.setdefault(key, set([mapping[key]])).add(lv)
		mapping.setdefault(key, lv)
	return mapping, conflicts, invalid


# --- Revit ------------------------------------------------------------------------

def id_value(element_id):
	value = getattr(element_id, 'Value', None)  # Revit 2024+
	if value is None:
		value = element_id.IntegerValue
	return int(value)


def param_text(p):
	if p is None:
		return ''
	if p.StorageType == StorageType.String:
		return (p.AsString() or '').strip()
	return (p.AsValueString() or '').strip() if p.HasValue else ''


def find_named(element, wanted):
	"""Parameter mit tolerantem Namensvergleich (Ä/AE, Leerzeichen, Gross/Klein)."""
	if element is None:
		return None
	p = element.LookupParameter(wanted)
	if p is not None:
		return p
	target = norm_name(wanted)
	for p in element.Parameters:
		if norm_name(p.Definition.Name) == target:
			return p
	return None


def value_inst_or_type(el, el_type, built_in, name):
	for target in (el, el_type):
		if target is None:
			continue
		p = target.get_Parameter(built_in) if built_in is not None else None
		if p is None:
			p = find_named(target, name)
		text = param_text(p)
		if text:
			return text
	return ''


def model_categories_with_elements(document):
	result = []
	for cat in document.Settings.Categories:
		if cat.CategoryType != CategoryType.Model:
			continue
		count = FilteredElementCollector(document).OfCategoryId(cat.Id) \
			.WhereElementIsNotElementType().GetElementCount()
		if count:
			result.append((cat.Name, cat.Id, count))
	result.sort(key=lambda c: c[0].lower())
	return result


def ask_for_categories(categories):
	form = Form()
	form.Text = 'LV-Nummer zuweisen - ' + ('TESTLAUF (es wird nichts geschrieben)' if TEST_RUN else 'SCHREIBEN')
	form.StartPosition = FormStartPosition.CenterScreen
	form.Size = Size(480, 600)
	form.TopMost = True
	box = CheckedListBox()
	box.CheckOnClick = True
	box.Dock = DockStyle.Fill
	for name, _, count in categories:
		box.Items.Add('{0}   ({1} Elemente)'.format(name, count))
	buttons = Panel()
	buttons.Dock = DockStyle.Bottom
	buttons.Height = 50
	ok = Button()
	ok.Text = 'OK'
	ok.DialogResult = DialogResult.OK
	ok.Size = Size(100, 30)
	ok.Location = Point(240, 10)
	cancel = Button()
	cancel.Text = 'Abbrechen'
	cancel.DialogResult = DialogResult.Cancel
	cancel.Size = Size(100, 30)
	cancel.Location = Point(350, 10)
	buttons.Controls.Add(ok)
	buttons.Controls.Add(cancel)
	label = Label()
	label.Text = 'Kategorien anhaken, deren Bauteile eine LV-Nummer bekommen sollen:'
	label.Dock = DockStyle.Top
	label.Height = 40
	form.Controls.Add(box)
	form.Controls.Add(buttons)
	form.Controls.Add(label)
	form.AcceptButton = ok
	form.CancelButton = cancel
	if form.ShowDialog() != DialogResult.OK:
		return None
	return [categories[int(i)] for i in box.CheckedIndices]


# --- Ausgabe ----------------------------------------------------------------------

def csv_field(value):
	text = '' if value is None else str(value)
	if ';' in text or '"' in text or '\n' in text:
		text = '"' + text.replace('"', '""') + '"'
	return text


def write_csv(path, rows):
	lines = [';'.join(csv_field(v) for v in row) for row in rows]
	with io.open(path, 'w', encoding='utf-8-sig', newline='') as f:
		f.write(u'\r\n'.join(lines) + u'\r\n')


# --- Hauptablauf -------------------------------------------------------------------

def lookup(database, conflicts, value):
	"""Gibt (lv, hinweis) zurueck: lv = None ohne Treffer, 'KONFLIKT' bei mehrdeutiger Datenbank."""
	key = norm_value(value)
	if not key or key not in database:
		return None, ''
	if key in conflicts:
		return 'KONFLIKT', 'Datenbank: ' + value + ' mehrfach mit ' + ', '.join(sorted(conflicts[key]))
	return database[key], ''


def run():
	if not DB_PATH or not os.path.isfile(DB_PATH):
		return 'FEHLER: Datenbank-CSV nicht gefunden: ' + DB_PATH
	database, conflicts, invalid = read_database(DB_PATH)
	if not database:
		return 'FEHLER: In der Datenbank wurde keine gueltige Zeile gefunden.'
	selected = ask_for_categories(model_categories_with_elements(doc))
	if not selected:
		return 'Abgebrochen bzw. keine Kategorie angehakt. Es wurde nichts veraendert.'

	type_cache = {}
	rows = []
	writes = {}  # Ziel-Element-ID -> {'p':, 'values': set, 'rows': [...]}

	for cat_name, cat_id, _ in selected:
		for el in FilteredElementCollector(doc).OfCategoryId(cat_id).WhereElementIsNotElementType():
			tid = el.GetTypeId()
			tkey = id_value(tid) if tid is not None else -1
			if tkey not in type_cache:
				t = doc.GetElement(tid) if tkey >= 0 else None
				type_cache[tkey] = {
					'el': t,
					'familie': param_text(t.get_Parameter(BuiltInParameter.SYMBOL_FAMILY_NAME_PARAM)) if t else '',
					'typ': param_text(t.get_Parameter(BuiltInParameter.SYMBOL_NAME_PARAM)) if t else '',
				}
			ti = type_cache[tkey]
			t = ti['el']
			modell = value_inst_or_type(el, t, BuiltInParameter.ALL_MODEL_MODEL, 'Modell')
			geraet = value_inst_or_type(el, t, None, DEVICE_PARAM)
			row = [id_value(el.Id), cat_name, ti['familie'], ti['typ'], modell, geraet]

			lv_m, note_m = lookup(database, conflicts, modell)
			lv_g, note_g = lookup(database, conflicts, geraet)
			if lv_m == 'KONFLIKT' or (lv_m is None and lv_g == 'KONFLIKT'):
				rows.append(row + ['', '', '', 'Datenbank-Konflikt', note_m or note_g])
				continue
			if lv_m and lv_g and lv_g != 'KONFLIKT' and lv_m != lv_g:
				rows.append(row + ['', '', '', 'Widerspruch',
					'Modell -> ' + lv_m + ', Geraetebezeichnung -> ' + lv_g])
				continue
			if lv_m:
				lv, source = lv_m, 'Modell'
			elif lv_g:
				lv, source = lv_g, 'Geraetebezeichnung'
			else:
				rows.append(row + ['', '', '', 'kein Treffer',
					'Modell und Geraetebezeichnung leer' if not modell and not geraet else 'nicht in der Datenbank'])
				continue

			# Ziel: Exemplarparameter, sonst Typparameter
			target_el, p = el, find_named(el, TARGET)
			if p is None and t is not None:
				target_el, p = t, find_named(t, TARGET)
			if p is None or p.StorageType != StorageType.String:
				rows.append(row + [source, lv, '', 'Zielparameter fehlt', "'" + TARGET + "' nicht gefunden oder kein Text"])
				continue
			existing = (p.AsString() or '').strip()
			if existing:
				if norm_value(existing) == norm_value(lv):
					rows.append(row + [source, lv, existing, 'bereits richtig', ''])
				else:
					rows.append(row + [source, lv, existing, 'abweichend (nicht ueberschrieben)',
						'vorhanden ' + existing + ', Datenbank ' + lv])
				continue
			if p.IsReadOnly:
				rows.append(row + [source, lv, '', 'schreibgeschuetzt', ''])
				continue
			key = id_value(target_el.Id)
			w = writes.setdefault(key, {'p': p, 'values': set(), 'rows': [], 'type': target_el is not el})
			w['values'].add(lv)
			r = row + [source, lv, '', '', '']
			w['rows'].append(r)
			rows.append(r)

	written = 0
	if not TEST_RUN and writes:
		TransactionManager.Instance.EnsureInTransaction(doc)
	try:
		for key, w in writes.items():
			if len(w['values']) > 1:
				for r in w['rows']:
					r[9] = 'Typ uneinheitlich'
					r[10] = 'Typparameter, aber verschiedene LV-Nummern: ' + ', '.join(sorted(w['values']))
				continue
			if TEST_RUN:
				for r in w['rows']:
					r[9] = 'wuerde geschrieben (Testlauf)'
				continue
			try:
				w['p'].Set(list(w['values'])[0])
				for r in w['rows']:
					r[9] = 'geschrieben'
				written += len(w['rows'])
			except Exception as ex:
				for r in w['rows']:
					r[9] = 'Schreibfehler'
					r[10] = 'belegt oder gesperrt? ' + str(ex)
	finally:
		if not TEST_RUN and writes:
			TransactionManager.Instance.TransactionTaskDone()

	folder = os.path.join(System.Environment.GetFolderPath(System.Environment.SpecialFolder.Desktop),
		'LV_Zuordnung_v3_' + datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S'))
	os.makedirs(folder)
	header = ['Element-ID', 'Kategorie', 'Familie', 'Typ', 'Modell', DEVICE_PARAM, 'Treffer ueber',
		'LV-Nummer Datenbank', 'LV-Nummer vorhanden', 'Status', 'Hinweis']
	write_csv(os.path.join(folder, '1_Ergebnis_alle_Bauteile.csv'), [header] + rows)
	ok_states = ('geschrieben', 'wuerde geschrieben (Testlauf)', 'bereits richtig')
	problems = [r for r in rows if r[9] not in ok_states]
	write_csv(os.path.join(folder, '2_Pruefliste.csv'), [header] + problems)

	counts = {}
	for r in rows:
		counts[r[9]] = counts.get(r[9], 0) + 1
	lines = ['FERTIG - ' + ('TESTLAUF: es wurde nichts geschrieben' if TEST_RUN else 'es wurde geschrieben'),
		'Kategorien: ' + ', '.join(c[0] for c in selected),
		'Datenbank: {0} Eintraege, {1} Konflikte, {2} unlesbare Zeilen'.format(len(database), len(conflicts), len(invalid)),
		'Bauteile: {0}'.format(len(rows))]
	for state in sorted(counts, key=lambda s: -counts[s]):
		lines.append('  {0}: {1}'.format(state, counts[state]))
	lines.append('Pruefliste: {0} Bauteile'.format(len(problems)))
	lines.append('Ergebnisordner: ' + folder)
	return '\n'.join(lines)


OUT = run()
