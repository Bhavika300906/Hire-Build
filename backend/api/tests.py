import json
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase


class _MemSnap:
    def __init__(self, doc_id, data):
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self):
        return dict(self._data) if self._data is not None else None


class _MemDocRef:
    def __init__(self, store, doc_id):
        self._store = store
        self.id = doc_id

    def get(self):
        return _MemSnap(self.id, self._store.get(self.id))

    def set(self, data):
        self._store[self.id] = dict(data)

    def update(self, data):
        self._store[self.id] = {**self._store[self.id], **data}

    def delete(self):
        self._store.pop(self.id, None)


class _MemCollection:
    def __init__(self, store):
        self._store = store
        self._filters = []

    def document(self, doc_id=None):
        return _MemDocRef(self._store, doc_id or uuid.uuid4().hex[:12])

    def where(self, filter=None, **_kwargs):
        clone = _MemCollection(self._store)
        clone._filters = [*self._filters, (filter.field_path, filter.op_string, filter.value)]
        return clone

    def stream(self):
        for doc_id, data in list(self._store.items()):
            if all(data.get(k) == v for k, _, v in self._filters):
                yield _MemSnap(doc_id, data)


class _MemDB:
    def __init__(self):
        self._collections = {}

    def collection(self, name):
        return _MemCollection(self._collections.setdefault(name, {}))


class HireBuildAPITests(SimpleTestCase):
    def setUp(self):
        self.db = _MemDB()
        self.patcher = patch("api.firebase.get_db", return_value=self.db)
        self.llm_patcher = patch.multiple(
            "api.services.settings",
            GEMINI_API_KEY="",
            GEMINI_MODEL="gemini-2.5-flash",
            GEMINI_FALLBACK_MODELS=["gemini-2.5-flash-lite", "gemini-2.0-flash"],
        )
        self.patcher.start()
        self.llm_patcher.start()
        self.addCleanup(self.patcher.stop)
        self.addCleanup(self.llm_patcher.stop)

    def _auth_header(self, token):
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    def test_auth_and_user_flow(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        res = self.client.post("/api/auth/signup", json.dumps({"name": "Aarav", "email": "aarav@college.edu", "password": "secret123"}), content_type="application/json")
        self.assertEqual(res.status_code, 201)
        token = res.json()["token"]

        dup = self.client.post("/api/auth/signup", json.dumps({"name": "Aarav", "email": "aarav@college.edu", "password": "secret123"}), content_type="application/json")
        self.assertEqual(dup.status_code, 409)

        login = self.client.post("/api/auth/login/", json.dumps({"email": "aarav@college.edu", "password": "secret123"}), content_type="application/json")
        self.assertEqual(login.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me", **self._auth_header(token)).json()["user"]["email"], "aarav@college.edu")
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_resume_parse_txt_and_pdf(self):
        token = self.client.post("/api/auth/guest").json()["token"]
        txt_file = SimpleUploadedFile("resume.txt", b"Python, React, SQL, and Docker experience.")
        res = self.client.post("/api/resume/parse", {"file": txt_file}, **self._auth_header(token))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(set(res.json()["skills"]), {"python", "react", "sql", "docker"})

        # Minimal valid single-page PDF containing "Python FastAPI".
        pdf_bytes = (
            b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
            b"2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj\n"
            b"3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>endobj\n"
            b"4 0 obj<< /Length 44 >>stream\nBT /F1 12 Tf 10 100 Td (Python FastAPI) Tj ET\nendstream endobj\n"
            b"5 0 obj<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>endobj\n"
            b"xref\n0 6\n0000000000 65535 f \n0000000009 00000 n \n0000000058 00000 n \n0000000115 00000 n \n0000000241 00000 n \n0000000334 00000 n \n"
            b"trailer<< /Size 6 /Root 1 0 R >>\nstartxref\n402\n%%EOF"
        )
        pdf_file = SimpleUploadedFile("cv.pdf", pdf_bytes, content_type="application/pdf")
        pdf_res = self.client.post("/api/resume/parse", {"file": pdf_file}, **self._auth_header(token))
        self.assertEqual(pdf_res.status_code, 200)
        self.assertIn("python", pdf_res.json()["skills"])

    def test_ideas_blueprint_sessions_chat_export_and_isolation(self):
        t1 = self.client.post("/api/auth/signup", json.dumps({"name": "User One", "email": "u1@test.edu", "password": "secret123"}), content_type="application/json").json()["token"]
        t2 = self.client.post("/api/auth/signup", json.dumps({"name": "User Two", "email": "u2@test.edu", "password": "secret123"}), content_type="application/json").json()["token"]

        form = {"name": "User One", "resume": "Python, React, NLP, FastAPI, Git", "role": "Full-Stack Developer", "level": "Undergraduate", "timeline": "1 month"}
        ideas_res = self.client.post("/api/ideas/generate", json.dumps(form), content_type="application/json", **self._auth_header(t1))
        self.assertEqual(ideas_res.status_code, 200)
        ideas = ideas_res.json()["ideas"]
        self.assertEqual(len(ideas), 5)
        self.assertTrue(ideas[0]["overall"] >= ideas[1]["overall"] >= ideas[2]["overall"])

        bp_res = self.client.post("/api/blueprints/generate", json.dumps({"idea": ideas[0], "form": form}), content_type="application/json", **self._auth_header(t1))
        self.assertEqual(bp_res.status_code, 200)
        self.assertIn("roadmap", bp_res.json()["blueprint"]["sections"])

        sess_res = self.client.post("/api/sessions", json.dumps({"idea": ideas[0], "form": form}), content_type="application/json", **self._auth_header(t1))
        self.assertEqual(sess_res.status_code, 201)
        sid = sess_res.json()["session"]["id"]

        self.assertEqual(len(self.client.get("/api/sessions", **self._auth_header(t1)).json()["sessions"]), 1)
        self.assertEqual(self.client.get(f"/api/sessions/{sid}", **self._auth_header(t2)).status_code, 404)

        chat_res = self.client.post(f"/api/sessions/{sid}/chat", json.dumps({"message": "What should I build first?"}), content_type="application/json", **self._auth_header(t1))
        self.assertEqual(chat_res.status_code, 200)
        self.assertEqual(len(chat_res.json()["chat"]), 2)

        # Gibberish input returns clarification without calling Gemini; timeline query returns roadmap/plan.
        with patch("api.services.call_llm_json") as llm_mock:
            gib = self.client.post(f"/api/sessions/{sid}/chat", json.dumps({"message": "ajbeksfbuibcaksbiduqfbwekafbawf"}), content_type="application/json", **self._auth_header(t1))
            self.assertEqual(gib.status_code, 200)
            self.assertIn("didn't quite catch that", gib.json()["reply"])
            llm_mock.assert_not_called()

        tl_res = self.client.post(f"/api/sessions/{sid}/chat", json.dumps({"message": "How should I break down my 4-week timeline?"}), content_type="application/json", **self._auth_header(t1))
        self.assertEqual(tl_res.status_code, 200)
        self.assertIn("Week", tl_res.json()["reply"])

        exp_res = self.client.get(f"/api/sessions/{sid}/export?format=raw", **self._auth_header(t1))
        self.assertEqual(exp_res.status_code, 200)
        self.assertIn(b"**Alignment score:**", exp_res.content)

        del_res = self.client.delete(f"/api/sessions/{sid}", **self._auth_header(t1))
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(len(self.client.get("/api/sessions", **self._auth_header(t1)).json()["sessions"]), 0)

    def test_local_db_fallback_without_credentials(self):
        self.patcher.stop()
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "db.json"
            with patch("api.firebase._LOCAL_DB_PATH", db_file), patch("api.firebase.settings.FIREBASE_CREDENTIALS_PATH", ""):
                res = self.client.post("/api/auth/signup", json.dumps({"name": "Local", "email": "local@test.edu", "password": "secret123"}), content_type="application/json")
                self.assertEqual(res.status_code, 201)
                self.assertTrue(db_file.exists())

    def test_guest_ephemeral_vs_registered_persistent(self):
        self.patcher.stop()
        with tempfile.TemporaryDirectory() as tmp:
            db_file = Path(tmp) / "db.json"
            with patch("api.firebase._LOCAL_DB_PATH", db_file), patch("api.firebase.settings.FIREBASE_CREDENTIALS_PATH", ""):
                guest_tok = self.client.post("/api/auth/guest").json()["token"]
                hdr = self._auth_header(guest_tok)
                form = {"name": "Guest", "resume": "Python, FastAPI, OpenCV, LLM, Flutter", "role": "Full-Stack Developer", "level": "Undergraduate", "timeline": "1 month"}
                ideas = self.client.post("/api/ideas/generate", json.dumps(form), content_type="application/json", **hdr).json()["ideas"]
                sess = self.client.post("/api/sessions", json.dumps({"idea": ideas[0], "form": form}), content_type="application/json", **hdr)
                self.assertEqual(sess.status_code, 201)
                # Guest data must NOT be written to persistent DB file.
                saved = json.loads(db_file.read_text("utf-8")) if db_file.exists() else {}
                self.assertEqual(saved.get("sessions", {}), {})
                # A fresh guest after refresh gets a clean empty workspace.
                guest2_tok = self.client.post("/api/auth/guest").json()["token"]
                self.assertEqual(self.client.get("/api/sessions", **self._auth_header(guest2_tok)).json()["sessions"], [])

    def test_profile_field_diversity_stack_shuffle_and_ideas_chat(self):
        tok = self.client.post("/api/auth/signup", json.dumps({"name": "Bhavika", "email": "b@test.edu", "password": "secret123"}), content_type="application/json").json()["token"]
        hdr = self._auth_header(tok)
        # Profile PUT updates CV & skills, keeps name and email immutable.
        prof = self.client.put("/api/profile", json.dumps({"name": "Hacked", "email": "x@y.com", "resume": "Python SQL Pandas Tableau", "cv_filename": "bhavika.pdf"}), content_type="application/json", **hdr)
        self.assertEqual(prof.status_code, 200)
        self.assertEqual(prof.json()["user"]["name"], "Bhavika")
        self.assertEqual(prof.json()["user"]["email"], "b@test.edu")
        self.assertEqual(prof.json()["user"]["cv_filename"], "bhavika.pdf")

        # Re-login returns saved CV so user doesn't need to re-upload.
        relogin = self.client.post("/api/auth/login", json.dumps({"email": "b@test.edu", "password": "secret123"}), content_type="application/json")
        self.assertIn("Pandas", relogin.json()["user"]["resume"])

        # Different fields receive distinct top ideas; 90 days & preferredStack work.
        da = self.client.post("/api/ideas/generate", json.dumps({"resume": "Python SQL Pandas", "role": "Data Analysis", "level": "Diploma", "timeline": "90 days", "preferredStack": ["tableau", "postgresql"]}), content_type="application/json", **hdr).json()["ideas"]
        sec = self.client.post("/api/ideas/generate", json.dumps({"resume": "Python Linux Docker", "role": "Cybersecurity", "level": "Experienced professional", "timeline": "90 days", "preferredStack": ["wireshark"]}), content_type="application/json", **hdr).json()["ideas"]
        self.assertNotEqual([i["id"] for i in da[:3]], [i["id"] for i in sec[:3]])
        self.assertIn("tableau", da[0]["skills"])

        # Ideas comparison chat replies with recommendation.
        ichat = self.client.post("/api/ideas/chat", json.dumps({"message": "Which idea is best for me?", "ideas": da, "form": {"role": "Data Analysis", "timeline": "90 days"}}), content_type="application/json", **hdr)
        self.assertEqual(ichat.status_code, 200)
        self.assertIn(da[0]["title"], ichat.json()["reply"])

        # Custom-pitched idea produces distinct problem/solution and unique stack tool descriptions.
        custom_bp = self.client.post("/api/blueprints/generate", json.dumps({
            "idea": {"title": "Elderly Medicine Alert", "problem": "Seniors mix up evening pills", "pitch": "", "skills": ["python", "react", "postgresql"]},
            "form": {"resume": "Python React PostgreSQL", "role": "Full-Stack Developer", "level": "Undergraduate", "timeline": "1 month", "preferredStack": ["python", "react", "postgresql"]},
        }), content_type="application/json", **hdr).json()["blueprint"]
        ov = {row["label"]: row["text"] for row in custom_bp["sections"]["overview"]}
        self.assertNotEqual(ov["The problem"], ov["Your solution"])
        stack_texts = [row["text"] for row in custom_bp["sections"]["stack"]]
        self.assertEqual(len(stack_texts), len(set(stack_texts)))

        # excluded_titles removes prior titles and exposes source="fallback" when key unset.
        first_res = self.client.post("/api/ideas/generate", json.dumps({
            "resume": "Python Linux Wireshark Docker", "role": "Cybersecurity", "domain": "FinTech",
            "targetCompany": "FinTech / Enterprise", "level": "Undergraduate", "timeline": "1 month",
        }), content_type="application/json", **hdr)
        self.assertEqual(first_res.json()["source"], "fallback")
        first_titles = [i["title"] for i in first_res.json()["ideas"]]
        second_res = self.client.post("/api/ideas/generate", json.dumps({
            "resume": "Python Linux Wireshark Docker", "role": "Cybersecurity", "domain": "FinTech",
            "targetCompany": "FinTech / Enterprise", "level": "Undergraduate", "timeline": "1 month",
            "excluded_titles": first_titles,
        }), content_type="application/json", **hdr)
        second_titles = [i["title"] for i in second_res.json()["ideas"]]
        self.assertTrue(set(first_titles).isdisjoint(set(second_titles)))

        # When GEMINI_API_KEY is configured and Gemini fails, return HTTP 502 instead of silent fallback.
        with patch("api.services.settings.GEMINI_API_KEY", "fake-key"), patch("google.genai.Client", side_effect=RuntimeError("bad key")):
            err_res = self.client.post("/api/ideas/generate", json.dumps({
                "resume": "Python PyTorch", "role": "Researcher (AI / ML)", "domain": "Healthcare",
                "level": "Master's student", "timeline": "90 days",
            }), content_type="application/json", **hdr)
            self.assertEqual(err_res.status_code, 502)
            self.assertEqual(err_res.json()["source"], "gemini_error")

        # Transient 503 UNAVAILABLE retries and succeeds on fallback model; persistent 503 returns 503.
        class _Resp:
            text = json.dumps({"ideas": [{"id": "g1", "title": "FinTech Fraud Mesh", "weeks": 4, "impact": 92, "pitch": "Detects anomalous transfers", "problem": "Delayed fraud checks", "roles": ["Cybersecurity"], "skills": ["python"], "tags": ["FinTech", "Security"], "features": ["a", "b", "c", "d", "e"], "stack": [["Python", "Detection engine"]]}]})

        class _FakeModels:
            def __init__(self, fail_all=False):
                self.calls = []
                self.fail_all = fail_all

            def generate_content(self, model, **_kwargs):
                self.calls.append(model)
                if self.fail_all or model == "gemini-2.5-flash":
                    raise RuntimeError("503 UNAVAILABLE: high demand")
                return _Resp()

        class _FakeClient:
            def __init__(self, fail_all=False):
                self.models = _FakeModels(fail_all=fail_all)

        with patch("api.services.settings.GEMINI_API_KEY", "fake-key"), patch("api.services.time.sleep"):
            client_ok = _FakeClient(fail_all=False)
            with patch("google.genai.Client", return_value=client_ok):
                ok_res = self.client.post("/api/ideas/generate", json.dumps({
                    "resume": "Python", "role": "Cybersecurity", "domain": "FinTech",
                    "level": "Undergraduate", "timeline": "1 month",
                }), content_type="application/json", **hdr)
                self.assertEqual(ok_res.status_code, 200)
                self.assertEqual(ok_res.json()["source"], "gemini")
                self.assertIn("gemini-2.5-flash-lite", client_ok.models.calls)

            client_busy = _FakeClient(fail_all=True)
            with patch("google.genai.Client", return_value=client_busy):
                busy_res = self.client.post("/api/ideas/generate", json.dumps({
                    "resume": "Python", "role": "Cybersecurity", "domain": "FinTech",
                    "level": "Undergraduate", "timeline": "1 month",
                }), content_type="application/json", **hdr)
                self.assertEqual(busy_res.status_code, 503)
                self.assertEqual(busy_res.json()["source"], "gemini_error")
