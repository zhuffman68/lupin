"""Small personal drop references loaded from a local file at startup."""
from datetime import date
import json
from urllib.parse import urlsplit

from .domain import WORLD


DROP_NOTES_FILE = 'drop-notes-v1.json'
DROP_WORKBOOK_FILE = 'drop-workbook-v1.json'
MAX_BYTES = 512 * 1024
MAX_REPORTS = 2_000
WORKBOOK_BYTES = 4 * 1024 * 1024
WORKBOOK_REPORTS = 15_000


def _label(value, limit):
    return isinstance(value, str) and 0 < len(value) <= limit and value.isprintable() and value == value.strip()


def _https_url(value):
    if not _label(value, 500) or any(ch.isspace() for ch in value) or '\\' in value:
        return False
    try:
        url = urlsplit(value)
        return url.scheme == 'https' and bool(url.hostname) and url.username is None and url.password is None
    except ValueError:
        return False


def _validated_row(raw, today):
    if not isinstance(raw, dict):
        return None
    fields = ('monster_id', 'monster_name', 'item_id', 'item_name', 'source_url', 'source_name', 'checked_on')
    row = {field: raw.get(field) for field in fields}
    if any(type(row[field]) is not int or not 0 < row[field] <= 2_147_483_647 for field in ('monster_id', 'item_id')):
        return None
    if any(not _label(row[field], 160) for field in ('monster_name', 'item_name', 'source_name')):
        return None
    if not _https_url(row['source_url']):
        return None
    try:
        checked = date.fromisoformat(row['checked_on'])
    except (TypeError, ValueError):
        return None
    if checked.isoformat() != row['checked_on'] or checked > today:
        return None
    if raw.get('quest') is True:
        row['quest'] = True
    return dict(row, source='local-note', category='item', rate=None)


def load_drop_notes(path, *, max_bytes=MAX_BYTES, max_reports=MAX_REPORTS):
    """Index by both identities so selecting a card only reads relevant rows."""
    try:
        with path.open('rb') as stream:
            raw = stream.read(max_bytes + 1)
        if len(raw) > max_bytes:
            return {}
        document = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        return {}
    if (not isinstance(document, dict) or type(document.get('schema_version')) is not int
            or document['schema_version'] != 1 or document.get('market') != WORLD):
        return {}
    reports = document.get('reports')
    if not isinstance(reports, list) or len(reports) > max_reports:
        return {}
    today = date.today()
    index = {}
    for raw in reports:
        row = _validated_row(raw, today)
        if row is not None:
            index.setdefault(('monsters', row['monster_id']), []).append(row)
            index.setdefault(('items', row['item_id']), []).append(row)
    return index


def load_local_drop_notes(database):
    notes = load_drop_notes(database.with_name(DROP_NOTES_FILE))
    workbook = load_drop_notes(database.with_name(DROP_WORKBOOK_FILE), max_bytes=WORKBOOK_BYTES, max_reports=WORKBOOK_REPORTS)
    for key, rows in workbook.items():
        notes.setdefault(key, []).extend(dict(r,origin='workbook') for r in rows)
    return notes
