import json
import os
import threading
import time
import uuid
from pathlib import Path

import firebase_admin
from django.conf import settings
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1 import FieldFilter

_LOCK = threading.Lock()
_LOCAL_DB_PATH = Path(settings.BASE_DIR) / ".local_db.json"


class _LocalSnap:
    def __init__(self, doc_id, data):
        self.id, self._data, self.exists = doc_id, data, data is not None

    def to_dict(self):
        return dict(self._data) if self._data is not None else None


class _LocalDocRef:
    def __init__(self, db, col_name, doc_id):
        self._db, self._col, self.id = db, col_name, doc_id

    def get(self):
        return _LocalSnap(self.id, self._db._read().get(self._col, {}).get(self.id))

    def set(self, data):
        self._db._mutate(self._col, self.id, dict(data))

    def update(self, data):
        cur = self.get().to_dict() or {}
        self._db._mutate(self._col, self.id, {**cur, **data})

    def delete(self):
        self._db._mutate(self._col, self.id, None)


class _LocalCollection:
    def __init__(self, db, name, filters=()):
        self._db, self._name, self._filters = db, name, filters

    def document(self, doc_id=None):
        return _LocalDocRef(self._db, self._name, doc_id or uuid.uuid4().hex[:12])

    def where(self, filter=None, **_kwargs):
        return _LocalCollection(self._db, self._name, (*self._filters, (filter.field_path, filter.value)))

    def stream(self):
        for doc_id, data in list(self._db._read().get(self._name, {}).items()):
            if all(data.get(k) == v for k, v in self._filters):
                yield _LocalSnap(doc_id, data)


class _MemDB:
    # Pure in-memory store for guest sessions (cleared automatically on server restart).
    def __init__(self):
        self._data = {}

    def _read(self):
        with _LOCK:
            return self._data

    def _mutate(self, col_name, doc_id, value):
        with _LOCK:
            col = self._data.setdefault(col_name, {})
            col.pop(doc_id, None) if value is None else col.__setitem__(doc_id, value)

    def collection(self, name):
        return _LocalCollection(self, name)


class _LocalDB:
    # JSON-backed Firestore fallback for registered users when Firebase credentials aren't configured.
    def _read(self):
        with _LOCK:
            return json.loads(_LOCAL_DB_PATH.read_text("utf-8")) if _LOCAL_DB_PATH.exists() else {}

    def _mutate(self, col_name, doc_id, value):
        with _LOCK:
            data = json.loads(_LOCAL_DB_PATH.read_text("utf-8")) if _LOCAL_DB_PATH.exists() else {}
            col = data.setdefault(col_name, {})
            col.pop(doc_id, None) if value is None else col.__setitem__(doc_id, value)
            _LOCAL_DB_PATH.write_text(json.dumps(data, indent=2), "utf-8")

    def collection(self, name):
        return _LocalCollection(self, name)


_GUEST_DB = _MemDB()


# Return ephemeral RAM store for guests, Firestore when credentials exist, or local JSON storage.
def get_db(ephemeral=False):
    if ephemeral:
        return _GUEST_DB
    raw_path = getattr(settings, "FIREBASE_CREDENTIALS_PATH", "")
    cred_path = str((Path(settings.BASE_DIR) / raw_path) if raw_path and not Path(raw_path).is_absolute() else raw_path)
    has_firebase = bool(
        (cred_path and Path(cred_path).exists())
        or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        or os.getenv("FIRESTORE_EMULATOR_HOST")
    )
    if not has_firebase:
        return _LocalDB()
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path) if cred_path and Path(cred_path).exists() else None
        firebase_admin.initialize_app(cred)
    return firestore.client()


# Convert an existing Firestore DocumentSnapshot into a plain dict with its document id.
def doc_to_dict(snap):
    return {**snap.to_dict(), "id": snap.id} if snap and snap.exists else None


# Execute create, get, list, update, or delete operations on Firestore or ephemeral guest store.
def crud_doc(collection, doc_id=None, action="get", data=None, user_id=None, ephemeral=False):
    col = get_db(ephemeral=ephemeral).collection(collection)
    if action == "list":
        query = col.where(filter=FieldFilter("user_id", "==", user_id)) if user_id else col
        docs = [doc_to_dict(s) for s in query.stream()]
        return sorted(docs, key=lambda d: d.get("createdAt", 0), reverse=True)
    if action == "create":
        ref = col.document(doc_id) if doc_id else col.document()
        payload = {**(data or {}), "createdAt": (data or {}).get("createdAt", int(time.time() * 1000))}
        ref.set(payload)
        return {**payload, "id": ref.id}
    ref = col.document(doc_id)
    existing = doc_to_dict(ref.get())
    if not existing or (user_id and existing.get("user_id") != user_id):
        return False if action == "delete" else None
    if action == "get":
        return existing
    if action == "update":
        ref.update(data or {})
        return {**existing, **(data or {})}
    if action == "delete":
        ref.delete()
        return True
    raise ValueError(f"Unsupported action: {action}")
