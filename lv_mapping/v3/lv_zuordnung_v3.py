# -*- coding: utf-8 -*-
"""Dynamo Python Script node: LV-Nummer aus Datenbank-CSV zuweisen (v3, ohne KI).

Startfenster mit drei Knoepfen:
  Testlauf               -> nichts schreiben, nur Ergebnis zeigen
  LV-Nummern zuweisen    -> schreiben
  LV-Nummern loeschen    -> nur die Werte loeschen, die dieses Skript eingetragen hat (PIN noetig)

Zuweisen, je Bauteil der gewaehlten Kategorien:
  1. 'Modell' in Spalte 1 der Datenbank suchen
  2. ohne Treffer: 'GERAETEBEZEICHNUNG' in Spalte 1 suchen
  Vergleich ohne Leerzeichen und ohne Gross-/Kleinschreibung.
  Passen Modell und Geraetebezeichnung auf UNTERSCHIEDLICHE LV-Nummern -> nichts schreiben, melden.
  Steht ein Wert in der Datenbank mehrfach mit unterschiedlichen LV-Nummern -> nichts schreiben, melden.
  LV_Nummer schon gefuellt -> nie ueberschreiben; weicht sie von der Datenbank ab -> melden.
  Jeder geschriebene Wert wird im Protokoll auf dem Desktop vermerkt
  (Ordner LV_Zuordnung_v3_Protokoll, eine Datei je Revit-Projekt).

Loeschen:
  Liest das Protokoll. Geloescht wird nur, wenn im Bauteil noch genau der Wert steht,
  den das Skript eingetragen hat. Von Hand eingetragene oder geaenderte Werte bleiben.
  Vorher: PIN-Abfrage und Rueckfrage mit Anzahl. Die geloeschten Werte werden als
  Sicherung in eine CSV geschrieben.

Inputs:  IN[0] Datenbank-CSV (Spalte 1 = Typ/Modell/Geraetebezeichnung, Spalte 2 = LV-Nummer)
         IN[1] Name des Parameters Geraetebezeichnung (leer = 'GERÄTEBEZEICHNUNG';
               Schreibweise mit Ae/Ä, Leerzeichen, _ und Gross/Klein egal)
         IN[2] Name des Zielparameters (leer = 'LV_Nummer')
Output:  Zusammenfassung; Dateien im Ergebnisordner auf dem Desktop.

Status: nur mit simulierten Daten getestet. Test in echtem Revit steht aus.
Kompatibel mit CPython3 und PythonNet3 (keine f-Strings)."""

import csv
import datetime
import hashlib
import io
import os
import re

import clr
clr.AddReference('RevitAPI')
clr.AddReference('RevitServices')
clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
import System
from Autodesk.Revit.DB import (BuiltInParameter, CategoryType, CheckoutStatus,
	FilteredElementCollector, StorageType, WorksharingUtils)
from RevitServices.Persistence import DocumentManager
from RevitServices.Transactions import TransactionManager
from System.Drawing import Point, Size
from System.Windows.Forms import (Button, CheckedListBox, DialogResult,
	DockStyle, Form, FormBorderStyle, FormStartPosition, Label, MessageBox,
	MessageBoxButtons, MessageBoxDefaultButton, MessageBoxIcon, Panel, TextBox)

doc = DocumentManager.Instance.CurrentDBDocument


def text_input(value):
	return '' if value is None else str(value).strip()


DB_PATH = text_input(IN[0])
DEVICE_PARAM = text_input(IN[1]) or 'GERÄTEBEZEICHNUNG'
TARGET = text_input(IN[2]) or 'LV_Nummer'

# SHA-256 der PIN. Die PIN selbst steht absichtlich nicht im Skript.
# Schutz gegen versehentliches Loeschen, kein Schutz gegen Absicht.
PIN_HASH = '38f25a8dd44ac515ac61cf4dcefcab73122333c8f2801d66f38ec7018f1abc39'

ACTION_TEST = 'test'
ACTION_WRITE = 'write'
ACTION_DELETE = 'delete'

JOURNAL_HEADER = ['UniqueId', 'Element-ID', 'Ebene', 'Parameter', 'Wert', 'Zeitpunkt']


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


def blocked_reason(element, p, is_type):
	"""Gruende, warum ein Parameter nicht geaendert werden darf. '' = frei.
	Wird VOR dem Schreiben geprueft, damit ein einzelnes gesperrtes Bauteil
	nicht die ganze Transaktion scheitern laesst."""
	if p.IsReadOnly:
		return 'schreibgeschuetzt'
	if doc.IsWorkshared:
		try:
			if WorksharingUtils.GetCheckoutStatus(doc, element.Id) == CheckoutStatus.OwnedByOtherUser:
				return 'von anderem Nutzer belegt'
		except Exception:
			pass
	if not is_type:
		group_id = getattr(element, 'GroupId', None)
		if group_id is not None and id_value(group_id) != -1:
			if not getattr(p.Definition, 'VariesAcrossGroups', False):
				return 'in Modellgruppe'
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


# --- Fenster ------------------------------------------------------------------------

def make_button(text, result, x, y, width, height):
	b = Button()
	b.Text = text
	b.DialogResult = result
	b.Size = Size(width, height)
	b.Location = Point(x, y)
	return b


def ask_action(journal_count):
	"""Startfenster. Gibt ACTION_TEST, ACTION_WRITE, ACTION_DELETE oder None zurueck."""
	form = Form()
	form.Text = 'LV-Nummern - ' + doc.Title
	form.StartPosition = FormStartPosition.CenterScreen
	form.FormBorderStyle = FormBorderStyle.FixedDialog
	form.MaximizeBox = False
	form.MinimizeBox = False
	form.Size = Size(440, 330)
	form.TopMost = True
	label = Label()
	label.Text = 'Was soll das Skript tun?'
	label.Location = Point(20, 15)
	label.Size = Size(380, 25)
	test = make_button('Testlauf (nichts schreiben)', DialogResult.Yes, 20, 45, 380, 40)
	write = make_button('LV-Nummern zuweisen', DialogResult.OK, 20, 95, 380, 40)
	delete = make_button('Vom Skript eingetragene LV-Nummern loeschen ({0})'.format(journal_count),
		DialogResult.Abort, 20, 145, 380, 40)
	delete.Enabled = journal_count > 0
	cancel = make_button('Abbrechen', DialogResult.Cancel, 300, 235, 100, 30)
	for c in (label, test, write, delete, cancel):
		form.Controls.Add(c)
	form.CancelButton = cancel
	result = form.ShowDialog()
	if result == DialogResult.Yes:
		return ACTION_TEST
	if result == DialogResult.OK:
		return ACTION_WRITE
	if result == DialogResult.Abort:
		return ACTION_DELETE
	return None


def ask_for_categories(categories, test_run):
	form = Form()
	form.Text = 'LV-Nummer zuweisen - ' + ('TESTLAUF (es wird nichts geschrieben)' if test_run else 'SCHREIBEN')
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
	ok = make_button('OK', DialogResult.OK, 240, 10, 100, 30)
	cancel = make_button('Abbrechen', DialogResult.Cancel, 350, 10, 100, 30)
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


def ask_pin():
	"""Gibt die eingegebene PIN zurueck, None bei Abbrechen."""
	form = Form()
	form.Text = 'PIN erforderlich'
	form.StartPosition = FormStartPosition.CenterScreen
	form.FormBorderStyle = FormBorderStyle.FixedDialog
	form.MaximizeBox = False
	form.MinimizeBox = False
	form.Size = Size(340, 180)
	form.TopMost = True
	label = Label()
	label.Text = 'Zum Loeschen bitte PIN eingeben:'
	label.Location = Point(20, 15)
	label.Size = Size(290, 25)
	box = TextBox()
	box.UseSystemPasswordChar = True
	box.Location = Point(20, 45)
	box.Size = Size(285, 25)
	ok = make_button('OK', DialogResult.OK, 95, 90, 100, 30)
	cancel = make_button('Abbrechen', DialogResult.Cancel, 205, 90, 100, 30)
	for c in (label, box, ok, cancel):
		form.Controls.Add(c)
	form.AcceptButton = ok
	form.CancelButton = cancel
	if form.ShowDialog() != DialogResult.OK:
		return None
	return box.Text or ''


def pin_ok(pin):
	return hashlib.sha256((pin or '').strip().encode('utf-8')).hexdigest() == PIN_HASH


def confirm_delete(count):
	answer = MessageBox.Show(
		'{0} LV-Nummern, die dieses Skript eingetragen hat, werden geloescht.\n\n'
		'Von Hand eingetragene Werte bleiben stehen.\n'
		'Rueckgaengig: direkt danach Strg + Z in Revit, oder erneut zuweisen.\n\n'
		'Jetzt loeschen?'.format(count),
		'LV-Nummern loeschen', MessageBoxButtons.YesNo, MessageBoxIcon.Warning,
		MessageBoxDefaultButton.Button2)
	return answer == DialogResult.Yes


# --- Dateien ----------------------------------------------------------------------

def desktop():
	return System.Environment.GetFolderPath(System.Environment.SpecialFolder.Desktop)


def csv_field(value):
	text = '' if value is None else str(value)
	if ';' in text or '"' in text or '\n' in text:
		text = '"' + text.replace('"', '""') + '"'
	return text


def write_csv(path, rows):
	lines = [';'.join(csv_field(v) for v in row) for row in rows]
	with io.open(path, 'w', encoding='utf-8-sig', newline='') as f:
		f.write(u'\r\n'.join(lines) + u'\r\n')


def result_folder(prefix):
	base = os.path.join(desktop(), prefix + datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S'))
	folder, number = base, 2
	while os.path.exists(folder):
		folder = base + '_' + str(number)
		number += 1
	os.makedirs(folder)
	return folder


def journal_path():
	"""Ein Protokoll je Revit-Projekt (nach Dateiname)."""
	name = re.sub(r'[^\w\-]+', '_', doc.Title or 'Projekt').strip('_') or 'Projekt'
	return os.path.join(desktop(), 'LV_Zuordnung_v3_Protokoll', name + '_eingetragen.csv')


def read_journal(path):
	if not os.path.isfile(path):
		return []
	with io.open(path, 'r', encoding='utf-8-sig', newline='') as f:
		rows = list(csv.reader(f, delimiter=';'))
	return [r for r in rows[1:] if len(r) >= 5 and r[0]]


def save_journal(path, entries):
	folder = os.path.dirname(path)
	if not os.path.isdir(folder):
		os.makedirs(folder)
	# je Bauteil und Parameter nur der letzte Eintrag
	latest = {}
	for e in entries:
		latest[(e[0], norm_name(e[3]))] = e
	write_csv(path, [JOURNAL_HEADER] + list(latest.values()))


# --- Zuweisen -----------------------------------------------------------------------

def lookup(database, conflicts, value):
	"""Gibt (lv, hinweis) zurueck: lv = None ohne Treffer, 'KONFLIKT' bei mehrdeutiger Datenbank."""
	key = norm_value(value)
	if not key or key not in database:
		return None, ''
	if key in conflicts:
		return 'KONFLIKT', 'Datenbank: ' + value + ' mehrfach mit ' + ', '.join(sorted(conflicts[key]))
	return database[key], ''


def assign(test_run, journal_file, journal):
	if not DB_PATH or not os.path.isfile(DB_PATH):
		return 'FEHLER: Datenbank-CSV nicht gefunden: ' + DB_PATH
	database, conflicts, invalid = read_database(DB_PATH)
	if not database:
		return 'FEHLER: In der Datenbank wurde keine gueltige Zeile gefunden.'
	selected = ask_for_categories(model_categories_with_elements(doc), test_run)
	if not selected:
		return 'Abgebrochen bzw. keine Kategorie angehakt. Es wurde nichts veraendert.'

	type_cache = {}
	rows = []
	writes = {}  # Ziel-Element-ID -> {'el':, 'p':, 'values': set, 'rows': [...], 'type': bool}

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
			is_type = target_el is not el
			reason = blocked_reason(target_el, p, is_type)
			if reason:
				rows.append(row + [source, lv, '', reason, 'nicht geschrieben'])
				continue
			key = id_value(target_el.Id)
			w = writes.setdefault(key, {'el': target_el, 'p': p, 'values': set(), 'rows': [], 'type': is_type})
			w['values'].add(lv)
			r = row + [source, lv, '', '', '']
			w['rows'].append(r)
			rows.append(r)

	new_entries = []
	now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
	if not test_run and writes:
		TransactionManager.Instance.EnsureInTransaction(doc)
	try:
		for key, w in writes.items():
			if len(w['values']) > 1:
				for r in w['rows']:
					r[9] = 'Typ uneinheitlich'
					r[10] = 'Typparameter, aber verschiedene LV-Nummern: ' + ', '.join(sorted(w['values']))
				continue
			if test_run:
				for r in w['rows']:
					r[9] = 'wuerde geschrieben (Testlauf)'
				continue
			value = list(w['values'])[0]
			try:
				w['p'].Set(value)
				for r in w['rows']:
					r[9] = 'geschrieben'
				new_entries.append([w['el'].UniqueId, key, 'Typ' if w['type'] else 'Exemplar',
					w['p'].Definition.Name, value, now])
			except Exception as ex:
				for r in w['rows']:
					r[9] = 'Schreibfehler'
					r[10] = str(ex)
	finally:
		if not test_run and writes:
			TransactionManager.Instance.TransactionTaskDone()

	if new_entries:
		save_journal(journal_file, journal + new_entries)

	folder = result_folder('LV_Zuordnung_v3_')
	header = ['Element-ID', 'Kategorie', 'Familie', 'Typ', 'Modell', DEVICE_PARAM, 'Treffer ueber',
		'LV-Nummer Datenbank', 'LV-Nummer vorhanden', 'Status', 'Hinweis']
	write_csv(os.path.join(folder, '1_Ergebnis_alle_Bauteile.csv'), [header] + rows)
	ok_states = ('geschrieben', 'wuerde geschrieben (Testlauf)', 'bereits richtig')
	problems = [r for r in rows if r[9] not in ok_states]
	write_csv(os.path.join(folder, '2_Pruefliste.csv'), [header] + problems)

	counts = {}
	for r in rows:
		counts[r[9]] = counts.get(r[9], 0) + 1
	lines = ['FERTIG - ' + ('TESTLAUF: es wurde nichts geschrieben' if test_run else 'es wurde geschrieben'),
		'Kategorien: ' + ', '.join(c[0] for c in selected),
		'Datenbank: {0} Eintraege, {1} Konflikte, {2} unlesbare Zeilen'.format(len(database), len(conflicts), len(invalid)),
		'Bauteile: {0}'.format(len(rows))]
	for state in sorted(counts, key=lambda s: -counts[s]):
		lines.append('  {0}: {1}'.format(state, counts[state]))
	lines.append('Pruefliste: {0} Bauteile'.format(len(problems)))
	if new_entries:
		lines.append('Im Protokoll vermerkt: {0} Werte'.format(len(new_entries)))
	lines.append('Ergebnisordner: ' + folder)
	return '\n'.join(lines)


# --- Loeschen -----------------------------------------------------------------------

KEEP_IN_JOURNAL = ('schreibgeschuetzt', 'von anderem Nutzer belegt', 'in Modellgruppe', 'Loeschfehler')


def delete(journal_file, journal):
	pin = ask_pin()
	if pin is None:
		return 'Abgebrochen. Es wurde nichts geloescht.'
	if not pin_ok(pin):
		return 'Falsche PIN. Es wurde nichts geloescht.'
	if not confirm_delete(len(journal)):
		return 'Abgebrochen. Es wurde nichts geloescht.'

	rows = []
	remaining = []
	TransactionManager.Instance.EnsureInTransaction(doc)
	try:
		for entry in journal:
			uid, eid, level, pname, written = entry[0], entry[1], entry[2], entry[3], entry[4]
			el = doc.GetElement(uid)
			p = find_named(el, pname) if el is not None else None
			current = (p.AsString() or '').strip() if p is not None and p.StorageType == StorageType.String else ''
			if el is None:
				status = 'Element nicht mehr vorhanden'
			elif p is None:
				status = 'Parameter fehlt'
			elif not current:
				status = 'bereits leer'
			elif norm_value(current) != norm_value(written):
				status = 'inzwischen geaendert (nicht geloescht)'
			else:
				status = blocked_reason(el, p, level == 'Typ')
				if not status:
					try:
						p.Set('')
						status = 'geloescht'
					except Exception as ex:
						status = 'Loeschfehler'
						current = current + ' / ' + str(ex)
			rows.append([eid, level, pname, written, current, status])
			if status in KEEP_IN_JOURNAL:
				remaining.append(entry)
	finally:
		TransactionManager.Instance.TransactionTaskDone()

	save_journal(journal_file, remaining)

	folder = result_folder('LV_Loeschen_v3_')
	write_csv(os.path.join(folder, 'Geloeschte_LV_Nummern.csv'),
		[['Element-ID', 'Ebene', 'Parameter', 'eingetragen vom Skript', 'Wert vor dem Loeschen', 'Status']] + rows)

	counts = {}
	for r in rows:
		counts[r[5]] = counts.get(r[5], 0) + 1
	lines = ['FERTIG - LOESCHEN', 'Eintraege im Protokoll: {0}'.format(len(journal))]
	for state in sorted(counts, key=lambda s: -counts[s]):
		lines.append('  {0}: {1}'.format(state, counts[state]))
	if remaining:
		lines.append('Noch im Protokoll (nicht loeschbar): {0}'.format(len(remaining)))
	lines.append('Sicherung der geloeschten Werte: ' + folder)
	return '\n'.join(lines)


# --- Start --------------------------------------------------------------------------

def run():
	path = journal_path()
	journal = read_journal(path)
	action = ask_action(len(journal))
	if action is None:
		return 'Abgebrochen. Es wurde nichts veraendert.'
	if action == ACTION_DELETE:
		return delete(path, journal)
	return assign(action == ACTION_TEST, path, journal)


OUT = run()
