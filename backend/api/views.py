import re
import uuid

from django.contrib.auth.hashers import check_password, make_password
from django.http import HttpResponse, JsonResponse

from .firebase import crud_doc
from .services import (
    api_route,
    build_chat_reply,
    build_ideas_chat_reply,
    export_blueprint_markdown,
    extract_resume_text,
    extract_skills,
    generate_blueprint,
    generate_ideas,
    make_token,
    missing_fields,
    parse_json_body,
)


# Parse JSON payload and validate required fields in one shared helper.
def require_json(request, required=()):
    data = parse_json_body(request)
    if data is None:
        return None, JsonResponse({"error": "Invalid JSON body."}, status=400)
    missing = missing_fields(data, required)
    if missing:
        return None, JsonResponse({"error": f"Missing required fields: {', '.join(missing)}"}, status=400)
    return data, None


# Format public user profile fields consistently without exposing password hashes.
def serialize_user(user):
    return {
        "id": user["id"], "name": user["name"], "email": user["email"],
        "is_guest": bool(user.get("is_guest")),
        "resume": user.get("resume", ""), "cv_filename": user.get("cv_filename", ""),
        "skills": user.get("skills", []),
    }


# Return JWT and serialized user payload for login, signup, and guest endpoints.
def auth_response(user, status=200):
    public_user = serialize_user(user)
    return JsonResponse({"token": make_token(public_user), "user": public_user}, status=status)


# Return API liveness status.
@api_route(["GET"], auth=False)
def health(request):
    return JsonResponse({"status": "ok"})


# Register a new user in Firestore with a hashed password and return a JWT.
@api_route(["POST"], auth=False)
def auth_signup(request):
    data, err = require_json(request, ("name", "email", "password"))
    if err:
        return err
    email = data["email"].strip().lower()
    if not re.match(r"^\S+@\S+\.\S+$", email):
        return JsonResponse({"error": "Please enter a valid email address."}, status=400)
    if len(data["password"]) < 6:
        return JsonResponse({"error": "Password must be at least 6 characters."}, status=400)
    if crud_doc("users", doc_id=email, action="get"):
        return JsonResponse({"error": "An account with this email already exists."}, status=409)
    user = crud_doc("users", doc_id=email, action="create", data={
        "name": data["name"].strip(), "email": email,
        "password_hash": make_password(data["password"]),
        "resume": "", "cv_filename": "", "skills": [],
    })
    return auth_response(user, status=201)


# Authenticate an existing user from Firestore and return a JWT with stored profile/CV.
@api_route(["POST"], auth=False)
def auth_login(request):
    data, err = require_json(request, ("email", "password"))
    if err:
        return err
    user = crud_doc("users", doc_id=data["email"].strip().lower(), action="get")
    if not user or not check_password(data["password"], user.get("password_hash", "")):
        return JsonResponse({"error": "Email or password is incorrect."}, status=401)
    return auth_response(user)


# Issue an ephemeral guest JWT whose sessions stay in memory only and reset on refresh/restart.
@api_route(["POST"], auth=False)
def auth_guest(request):
    return auth_response({"id": f"guest-{uuid.uuid4().hex[:8]}", "name": "Guest", "email": "guest", "is_guest": True})


# Return the currently authenticated user profile from DB (or ephemeral guest info).
@api_route(["GET"])
def auth_me(request):
    if request.user.get("is_guest"):
        return JsonResponse({"user": serialize_user(request.user)})
    doc = crud_doc("users", doc_id=request.user["email"], action="get")
    return JsonResponse({"user": serialize_user(doc or request.user)})


# Read or update a registered user's stored CV/PDF data while keeping name and email immutable.
@api_route(["GET", "PUT", "PATCH"])
def user_profile(request):
    if request.user.get("is_guest"):
        return JsonResponse({"error": "Sign up or log in to save a permanent profile."}, status=403)
    if request.method == "GET":
        doc = crud_doc("users", doc_id=request.user["email"], action="get")
        return JsonResponse({"user": serialize_user(doc or request.user)})
    data, err = require_json(request)
    if err:
        return err
    resume = str(data.get("resume", "")).strip()
    updates = {"resume": resume, "skills": extract_skills(resume)}
    if "cv_filename" in data:
        updates["cv_filename"] = str(data.get("cv_filename") or "").strip()
    updated = crud_doc("users", doc_id=request.user["email"], action="update", data=updates)
    if not updated:
        return JsonResponse({"error": "Profile not found."}, status=404)
    return JsonResponse({"user": serialize_user(updated)})


# Parse an uploaded .pdf/.txt resume or raw text, extract skills, and auto-save CV for registered users.
@api_route(["POST"])
def resume_parse(request):
    text = extract_resume_text(request)
    if not text:
        return JsonResponse({"error": "Upload a .pdf/.txt file or provide resume text."}, status=400)
    skills = extract_skills(text)
    upload = request.FILES.get("file")
    filename = upload.name if upload else str((parse_json_body(request) or {}).get("cv_filename") or "")
    if not request.user.get("is_guest") and (upload or request.GET.get("save") == "1"):
        crud_doc("users", doc_id=request.user["email"], action="update", data={
            "resume": text, "skills": skills, **({"cv_filename": filename} if filename else {}),
        })
    return JsonResponse({"text": text, "skills": skills, "char_count": len(text), "cv_filename": filename})


# Generate and rank 5 profile-, domain-, and company-tailored project ideas with source indicator.
@api_route(["POST"])
def ideas_generate(request):
    data, err = require_json(request, ("level", "timeline"))
    if err:
        return err
    resume = str(data.get("resume") or data.get("resume_text") or "").strip()
    role = str(data.get("role") or data.get("target_role") or "").strip()
    if not resume or not role:
        return JsonResponse({"error": "Missing required fields: resume, role"}, status=400)
    if not request.user.get("is_guest"):
        crud_doc("users", doc_id=request.user["email"], action="update", data={
            "resume": resume, "skills": extract_skills(resume),
        })
    skills, ideas, source = generate_ideas(data)
    return JsonResponse({"skills": skills, "ideas": ideas, "source": source})


# Answer follow-up comparison questions across generated ideas on the Ideas page.
@api_route(["POST"])
def ideas_chat(request):
    data, err = require_json(request)
    if err:
        return err
    question = str(data.get("message") or data.get("question") or "").strip()
    if not question:
        return JsonResponse({"error": "Missing required field: message"}, status=400)
    reply = build_ideas_chat_reply(question, data.get("ideas") or [], data.get("form") or {})
    return JsonResponse({"reply": reply})


# Check that required resume, role, level, and timeline fields exist (supporting field aliases).
def _valid_profile(form):
    return bool((form.get("resume") or form.get("resume_text")) and (form.get("role") or form.get("target_role")) and not missing_fields(form, ("level", "timeline")))


# Generate a structured 5-tab blueprint from a selected or custom project idea and user profile.
@api_route(["POST"])
def blueprints_generate(request):
    data, err = require_json(request, ("idea",))
    if err:
        return err
    form = data.get("form") if isinstance(data.get("form"), dict) else data
    if not isinstance(data["idea"], dict) or not data["idea"].get("title") or not _valid_profile(form):
        return JsonResponse({"error": "Provide a valid idea object and resume/role/level/timeline."}, status=400)
    return JsonResponse({"blueprint": generate_blueprint(data["idea"], form)})


# List all saved blueprint sessions for the user or create and persist a new session.
@api_route(["GET", "POST"])
def sessions_collection(request):
    is_guest = bool(request.user.get("is_guest"))
    if request.method == "GET":
        return JsonResponse({"sessions": crud_doc("sessions", action="list", user_id=request.user["id"], ephemeral=is_guest)})
    data, err = require_json(request)
    if err:
        return err
    bp = data.get("blueprint")
    if not bp:
        form = data.get("form") if isinstance(data.get("form"), dict) else data
        if not isinstance(data.get("idea"), dict) or not data["idea"].get("title") or not _valid_profile(form):
            return JsonResponse({"error": "Provide either blueprint or idea + form fields."}, status=400)
        bp = generate_blueprint(data["idea"], form)
    session = crud_doc("sessions", action="create", data={
        "user_id": request.user["id"], "blueprint": bp, "chat": data.get("chat", []),
    }, ephemeral=is_guest)
    return JsonResponse({"session": session}, status=201)


# Retrieve or delete a single saved project session owned by the authenticated user.
@api_route(["GET", "DELETE"])
def session_detail(request, session_id):
    action = "delete" if request.method == "DELETE" else "get"
    result = crud_doc("sessions", doc_id=session_id, action=action, user_id=request.user["id"], ephemeral=bool(request.user.get("is_guest")))
    if not result:
        return JsonResponse({"error": "Session not found."}, status=404)
    return JsonResponse({"deleted": True, "id": session_id} if action == "delete" else {"session": result})


# Append a follow-up question and AI/fallback answer to a saved session's chat log.
@api_route(["POST"])
def session_chat(request, session_id):
    data, err = require_json(request)
    if err:
        return err
    question = str(data.get("message") or data.get("question") or "").strip()
    if not question:
        return JsonResponse({"error": "Missing required field: message"}, status=400)
    is_guest = bool(request.user.get("is_guest"))
    session = crud_doc("sessions", doc_id=session_id, action="get", user_id=request.user["id"], ephemeral=is_guest)
    if not session:
        return JsonResponse({"error": "Session not found."}, status=404)
    reply = build_chat_reply(question, session["blueprint"])
    chat = [*session.get("chat", []), {"role": "user", "text": question}, {"role": "assistant", "text": reply}]
    crud_doc("sessions", doc_id=session_id, action="update", data={"chat": chat}, user_id=request.user["id"], ephemeral=is_guest)
    return JsonResponse({"reply": reply, "chat": chat})


# Export a saved session's blueprint as a Markdown README (JSON or raw ?format=raw).
@api_route(["GET"])
def session_export(request, session_id):
    session = crud_doc("sessions", doc_id=session_id, action="get", user_id=request.user["id"], ephemeral=bool(request.user.get("is_guest")))
    if not session:
        return JsonResponse({"error": "Session not found."}, status=404)
    bp = session["blueprint"]
    markdown = export_blueprint_markdown(bp)
    slug = re.sub(r"[^a-z0-9]+", "-", bp["title"].lower()).strip("-") or "blueprint"
    filename = f"{slug}-README.md"
    if request.GET.get("format") == "raw":
        resp = HttpResponse(markdown, content_type="text/markdown; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="{filename}"'
        return resp
    return JsonResponse({"filename": filename, "markdown": markdown})
