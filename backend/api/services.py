import json
import logging
import math
import random
import re
import time
import uuid
from functools import wraps

logger = logging.getLogger(__name__)


class LLMError(Exception):
    # Raised when a configured Gemini API call fails instead of silently falling back.
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status

import jwt
from django.conf import settings
from django.http import JsonResponse
from pypdf import PdfReader

SKILL_KEYWORDS = [
    "python", "javascript", "typescript", "react", "node", "express", "html", "css",
    "tailwind", "sql", "postgresql", "mongodb", "firebase", "java", "c++", "kotlin",
    "swift", "flutter", "django", "flask", "fastapi", "pandas", "numpy", "scikit-learn",
    "tensorflow", "pytorch", "opencv", "nlp", "llm", "docker", "kubernetes", "aws",
    "linux", "git", "figma", "excel", "tableau", "matlab", "powerbi", "wireshark",
]

TIMELINE_WEEKS = {"2 weeks": 2, "1 month": 4, "2–3 months": 10, "2-3 months": 10, "90 days": 13}

RUBRIC = [
    {"key": "skill", "label": "Skill match", "weight": 0.35},
    {"key": "role", "label": "Role relevance", "weight": 0.25},
    {"key": "feasibility", "label": "Feasibility", "weight": 0.20},
    {"key": "impact", "label": "Portfolio impact", "weight": 0.20},
]

PHASES = [
    "Plan scope, sketch screens, and set up the repo",
    "Build the core feature end to end",
    "Add secondary features and handle edge cases",
    "Polish the UI and write tests",
    "Deploy, record a demo, and write the README",
]

IDEAS = [
    {
        "id": "med-lens", "title": "Medicine Strip & Prescription Safety Lens", "weeks": 5, "impact": 94,
        "audience": "elderly patients and caregivers managing multiple prescriptions",
        "pitch": "Snap a medicine blister pack or handwritten Rx to hear plain-language dosage timing, food rules, and dangerous drug-interaction alerts.",
        "problem": "Millions of patients misread tiny blister-pack labels or mix incompatible drugs, causing preventable emergency visits.",
        "resumeHook": "a vision-and-LLM medication safety assistant for patients and caregivers",
        "roles": ["Mobile Developer", "ML Engineer", "Full-Stack Developer", "Researcher (AI / ML)"],
        "skills": ["python", "opencv", "llm", "flutter", "fastapi"], "tags": ["HealthTech", "Computer vision"],
        "features": ["Blister-pack OCR and pill lookup", "Drug-to-drug conflict check", "Regional voice reminders", "Caregiver missed-dose alert", "Offline medicine cabinet log"],
        "stack": [["OpenCV + OCR", "Crops curved foil packs and sharpens low-light labels."], ["FastAPI + LLM", "Extracts structured dosage schedules and flags interactions."], ["Flutter", "Camera-first mobile app with voice playback."]],
    },
    {
        "id": "sub-shield", "title": "Dark-Pattern & Hidden Fee Detector", "weeks": 4, "impact": 90,
        "audience": "everyday online shoppers and subscription users",
        "pitch": "Browser extension and dashboard that flags manipulative checkout timers, pre-checked add-ons, and buried auto-renewal traps before you pay.",
        "problem": "Websites use deceptive UI patterns and fine-print renewals that silently drain users' accounts every month.",
        "resumeHook": "a real-time consumer protection analyzer that detects checkout dark patterns",
        "roles": ["Frontend Developer", "Full-Stack Developer", "ML Engineer", "Cybersecurity"],
        "skills": ["javascript", "typescript", "react", "python", "nlp"], "tags": ["Consumer protection", "NLP"],
        "features": ["Live DOM dark-pattern scanner", "T&C cancellation-trap summary", "Auto-renewal calendar alerts", "Community-verified store risk score", "One-click cancel playbook"],
        "stack": [["TypeScript + React", "Browser extension overlay and personal subscription audit."], ["Python + NLP", "Classifies deceptive clauses in terms and checkout text."], ["PostgreSQL", "Stores crowdsourced merchant dark-pattern reports."]],
    },
    {
        "id": "commute-pulse", "title": "Live Transit Crowding & Safe Last-Mile Router", "weeks": 5, "impact": 88,
        "audience": "daily bus, metro, and late-evening commuters",
        "pitch": "Predicts incoming bus/train crowding and recommends well-lit, active last-mile walking stretches using live check-ins and delay feeds.",
        "problem": "Standard maps ignore whether a bus is too packed to board or whether a shortcut street is dark and deserted at night.",
        "resumeHook": "a real-time transit crowding predictor and safety-aware commuter router",
        "roles": ["Data Scientist", "Data Analysis", "Backend Developer", "Mobile Developer", "Full-Stack Developer"],
        "skills": ["python", "pandas", "fastapi", "postgresql", "react"], "tags": ["Urban mobility", "Real-time"],
        "features": ["Live seat/crowd level predictions", "Delay variance by stop and hour", "Well-lit last-mile walk scoring", "One-tap commuter check-in", "Offline route fallback"],
        "stack": [["Python + pandas", "Models stop-level arrival delay and crowding patterns."], ["FastAPI", "Low-latency routing and live check-in ingestion."], ["PostgreSQL", "Geospatial stop, safety, and telemetry history."], ["React", "Mobile-friendly live commuter map."]],
    },
    {
        "id": "lifeline-match", "title": "Verified Emergency Blood & Platelet Proximity Router", "weeks": 4, "impact": 96,
        "audience": "hospital blood banks and verified local donors",
        "pitch": "Replaces chaotic WhatsApp forwards with hospital-verified urgent requests, compatibility matching, cooldown tracking, and instant radius alerts.",
        "problem": "During medical emergencies, families waste critical hours chasing outdated donor lists and incompatible blood groups.",
        "resumeHook": "a hospital-verified emergency blood matching and dispatch platform",
        "roles": ["Backend Developer", "Full-Stack Developer", "Mobile Developer"],
        "skills": ["node", "postgresql", "docker", "react", "flutter"], "tags": ["Emergency response", "CivicTech"],
        "features": ["Hospital-verified request tokens", "ABO/Rh compatibility and cooldown rules", "Radius-based donor dispatch", "Live fulfillment lock to stop duplicate calls", "Audit log for blood banks"],
        "stack": [["Node + Express", "Handles matching rules and rate-limited alerts."], ["PostgreSQL", "Enforces donor cooldowns and atomic request locks."], ["React / Flutter", "Fast emergency intake and donor confirmation."], ["Docker", "Reproducible deployment for clinics."]],
    },
    {
        "id": "clause-guard", "title": "Rental Lease & Freelance Contract Red-Flag Auditor", "weeks": 4, "impact": 91,
        "audience": "renters, gig workers, and first-time freelancers",
        "pitch": "Upload any lease or client contract PDF to uncover hidden penalty traps, unfair IP/deposit clauses, and copy-paste counter-proposals.",
        "problem": "People sign dense legal PDFs they cannot afford a lawyer to review, losing security deposits or rights to their own work.",
        "resumeHook": "a clause-level legal document risk auditor with negotiation rewrites",
        "roles": ["Full-Stack Developer", "ML Engineer", "Researcher (AI / ML)"],
        "skills": ["python", "nlp", "llm", "fastapi", "react"], "tags": ["LegalTech", "Document AI"],
        "features": ["PDF clause segmentation and risk heatmap", "Unfair penalty and lock-in detection", "Plain-English clause translation", "Polite counter-clause generator", "Side-by-side redline export"],
        "stack": [["Python + FastAPI", "Extracts PDF clauses and runs structured risk checks."], ["LLM + NLP", "Benchmarks clauses against tenant and labor norms."], ["React", "Interactive highlighted contract viewer."]],
    },
    {
        "id": "fresh-keep", "title": "Produce Freshness & Zero-Waste Kitchen Predictor", "weeks": 6, "impact": 87,
        "audience": "households, hostels, and neighborhood produce shops",
        "pitch": "Scan groceries or cold-storage crates to estimate remaining shelf life from visual cues and trigger timely meal or discount alerts before spoilage.",
        "problem": "Over 30% of household and small-shop produce spoils unnoticed in fridges and backrooms due to poor visibility.",
        "resumeHook": "a computer-vision shelf-life estimator that cuts household and shop food waste",
        "roles": ["ML Engineer", "Data Scientist", "Mobile Developer"],
        "skills": ["python", "tensorflow", "opencv", "flutter", "firebase"], "tags": ["Sustainability", "Computer vision"],
        "features": ["Camera ripeness and bruise classifier", "Expiry-date OCR from packaged goods", "Dynamic spoilage countdown alerts", "Use-first meal or markdown suggestions", "Waste-savings tracker"],
        "stack": [["TensorFlow + OpenCV", "Scores surface bruising and ripeness stages."], ["Flutter", "Quick fridge/crate scan workflow."], ["Firebase", "Syncs pantry countdowns and push reminders."]],
    },
    {
        "id": "walk-able", "title": "Sidewalk Accessibility & Hazard Router", "weeks": 6, "impact": 93,
        "audience": "wheelchair users, elderly pedestrians, and visually impaired commuters",
        "pitch": "Detects broken curb ramps, blocked footpaths, and open drains from street photos to compute genuinely step-free urban walking routes.",
        "problem": "Navigation apps route pedestrians onto stairs, broken pavements, and flooded crossings that make cities impassable for wheelchair users.",
        "resumeHook": "a vision-assisted urban accessibility mapper and step-free pedestrian router",
        "roles": ["Frontend Developer", "ML Engineer", "Full-Stack Developer", "Researcher (AI / ML)"],
        "skills": ["python", "pytorch", "react", "typescript", "postgresql"], "tags": ["Accessibility", "GeoAI"],
        "features": ["Street-photo obstacle detector", "Step-free and slope-aware routing", "Temporary construction detour reporting", "Community photo verification", "Municipal issue export"],
        "stack": [["PyTorch", "Detects curbs, stairs, and footpath obstructions."], ["PostgreSQL", "Stores weighted accessibility graph segments."], ["React + TypeScript", "High-contrast accessible map interface."]],
    },
    {
        "id": "scam-bouncer", "title": "Fake Job, Phishing & Voice-Clone Scam Screener", "weeks": 5, "impact": 95,
        "audience": "job seekers, students, and senior citizens targeted by scammers",
        "pitch": "Paste a suspicious offer letter, payment link, or short call clip to verify domain provenance, metadata tampering, and synthetic voice artifacts.",
        "problem": "Job scams, UPI collect frauds, and AI voice-cloning calls trick victims before they can verify who is actually contacting them.",
        "resumeHook": "a multi-signal fraud screener for fake job offers, phishing links, and voice clones",
        "roles": ["Cybersecurity", "Backend Developer", "ML Engineer", "Researcher (AI / ML)", "DevOps / Cloud Engineer"],
        "skills": ["python", "pytorch", "fastapi", "docker", "aws"], "tags": ["Cybersecurity", "Anti-fraud"],
        "features": ["Offer-letter PDF metadata and logo check", "Domain age and lookalike URL analysis", "Audio deepfake spectrogram classifier", "Explainable scam risk breakdown", "Shareable warning card for family"],
        "stack": [["FastAPI + Python", "Runs WHOIS, PDF forensics, and risk scoring."], ["PyTorch", "Detects synthetic speech artifacts in short clips."], ["Docker + AWS", "Isolated sandbox for inspecting untrusted files."]],
    },
    {
        "id": "watt-wise", "title": "Outage & Inverter Micro-Load Scheduler", "weeks": 4, "impact": 89,
        "audience": "homes, rural clinics, and remote workers facing power cuts",
        "pitch": "Forecasts grid outage windows and schedules battery/solar charging plus heavy appliances so critical Wi-Fi, medical, and fridge loads never drop.",
        "problem": "Unplanned power cuts drain home inverters rapidly when geysers, pumps, or ACs run blindly right before an outage.",
        "resumeHook": "an outage-aware energy load balancer for backup inverters and solar homes",
        "roles": ["DevOps / Cloud Engineer", "Backend Developer", "Data Scientist", "Data Analysis"],
        "skills": ["python", "pandas", "docker", "postgresql", "aws"], "tags": ["CleanTech", "IoT"],
        "features": ["Outage likelihood forecast from grid logs", "Battery runtime simulator by appliance", "Automated smart-plug load shedding", "Peak-tariff charging schedule", "Telegram/SMS low-reserve alert"],
        "stack": [["Python + pandas", "Predicts outage risk and battery depletion curves."], ["PostgreSQL", "Time-series power telemetry storage."], ["Docker + AWS", "Always-on worker polling feeds and smart plugs."]],
    },
    {
        "id": "drain-watch", "title": "Hyperlocal Waterlogging & Heat-Stress Forecaster", "weeks": 5, "impact": 92,
        "audience": "city commuters, delivery riders, and emergency responders",
        "pitch": "Fuses rainfall radar, street elevation, and citizen flood photos to warn commuters which underpasses will flood 2 hours before peak rain.",
        "problem": "City-wide weather alerts never tell you which specific underpass is knee-deep in water or which route has dangerous heat exposure.",
        "resumeHook": "a hyperlocal street-flooding and heat-stress forecasting dashboard",
        "roles": ["Data Scientist", "Data Analysis", "Researcher (AI / ML)", "Frontend Developer"],
        "skills": ["python", "pandas", "numpy", "opencv", "react"], "tags": ["ClimateTech", "GeoData"],
        "features": ["2-hour street flooding probability map", "Photo-verified water-depth estimation", "Heat-index shaded route option", "Two-wheeler safe-passage alerts", "Open civic incident feed"],
        "stack": [["Python + NumPy + pandas", "Combines elevation contours with live rainfall cells."], ["OpenCV", "Estimates curb-level water depth from photos."], ["React", "Real-time neighborhood hazard map."]],
    },
    {
        "id": "er-vault", "title": "Offline-First Emergency Medical QR Pass", "weeks": 4, "impact": 94,
        "audience": "travelers, solo residents, and chronic-condition patients",
        "pitch": "Zero-knowledge encrypted health vault that generates a lock-screen QR pass revealing allergies, blood group, and ECGs to paramedics with an audit trail.",
        "problem": "When someone collapses alone or in an accident, ER doctors lose crucial minutes without knowing allergies, implants, or medications.",
        "resumeHook": "an encrypted emergency medical QR locker built for offline paramedic access",
        "roles": ["Backend Developer", "DevOps / Cloud Engineer", "Mobile Developer", "Cybersecurity"],
        "skills": ["node", "typescript", "postgresql", "docker", "kubernetes"], "tags": ["HealthTech", "Security"],
        "features": ["Client-side encrypted medical summary", "Time-limited ER QR code & offline card", "Instant emergency contact ping on scan", "Tamper-evident access audit log", "Doctor-verified document badges"],
        "stack": [["TypeScript + Node", "Zero-knowledge token verification and scan alerts."], ["PostgreSQL", "Stores encrypted blobs and immutable scan logs."], ["Docker + Kubernetes", "High-availability deployment with strict isolation."]],
    },
    {
        "id": "sign-bridge", "title": "Classroom Sign-Language & STEM Jargon Bridge", "weeks": 6, "impact": 93,
        "audience": "deaf and hard-of-hearing students in technical classes",
        "pitch": "Live lecture captioner tuned to technical STEM vocabulary paired with webcam sign-gesture recognition so students can ask questions seamlessly.",
        "problem": "Standard auto-captions mangle technical terms like 'eigenvalue' or 'mutex', isolating deaf students during fast lectures.",
        "resumeHook": "a real-time STEM-aware captioning and sign-gesture classroom bridge",
        "roles": ["Researcher (AI / ML)", "ML Engineer", "Frontend Developer"],
        "skills": ["python", "pytorch", "javascript", "react", "fastapi"], "tags": ["Accessibility", "Multimodal AI"],
        "features": ["Custom course-glossary speech correction", "Webcam hand-landmark sign phrase recognizer", "Live transcript with formula cards", "One-click text-to-speech question handoff", "Searchable lecture notes export"],
        "stack": [["PyTorch + FastAPI", "Streams gesture landmark classification and glossary fixing."], ["React + JavaScript", "Low-latency classroom caption and webcam view."]],
    },
    {
        "id": "er-wait-pulse", "title": "Hospital ER Wait-Time & Bottleneck Analyzer", "weeks": 4, "impact": 91,
        "audience": "clinic administrators and families choosing urgent-care centers",
        "pitch": "Analyzes triage arrival logs, bed turnover, and seasonal flu spikes to forecast emergency-room congestion and flag nearest fast-triage clinics.",
        "problem": "Patients wait 4+ hours in overcrowded ERs while nearby clinics sit underutilized because wait bottlenecks aren't forecast.",
        "resumeHook": "an operational healthcare queue & bottleneck analytics platform",
        "roles": ["Data Analysis", "Data Scientist", "Full-Stack Developer"],
        "skills": ["python", "pandas", "sql", "tableau", "excel"], "tags": ["Data Analysis", "HealthOps"],
        "features": ["Hourly triage arrival cohort charts", "Shift-handover delay breakdown", "Seasonal surge capacity forecast", "Nearest low-wait clinic comparison", "Automated weekly ops brief"],
        "stack": [["Python + pandas", "Cleans HL7/CSV intake timestamps and detects bottlenecks."], ["SQL + PostgreSQL", "Aggregates wait-time cohorts by triage severity."], ["Tableau / React", "Interactive ops and public wait-time views."]],
    },
    {
        "id": "utility-leak", "title": "Utility Bill Anomaly & Water-Leak Detective", "weeks": 3, "impact": 88,
        "audience": "apartments, hostels, and small businesses facing surprise bills",
        "pitch": "Ingests smart-meter CSVs and monthly electricity/water bills to spot silent pipe leaks, faulty meter tariffs, and phantom overnight appliance loads.",
        "problem": "Hidden toilet/pipe leaks and wrong utility tariff slabs quietly cost households thousands before a shocking monthly bill arrives.",
        "resumeHook": "a time-series utility anomaly & leak-detection analytics tool",
        "roles": ["Data Analysis", "Data Scientist", "Backend Developer"],
        "skills": ["python", "pandas", "sql", "excel", "powerbi"], "tags": ["Data Analysis", "CivicTech"],
        "features": ["Overnight baseline drift detector", "Tariff-slab billing verification", "Leak-vs-occupancy classifier", "Neighbor benchmark percentile", "Dispute evidence PDF report"],
        "stack": [["Python + pandas", "Computes rolling overnight baselines and z-score spikes."], ["SQL", "Tracks multi-month meter intervals and tariff tiers."], ["PowerBI / Excel", "Drill-down anomaly summary for housing societies."]],
    },
    {
        "id": "shadow-port", "title": "Home Wi-Fi & Shadow-Device Intrusion Sentinel", "weeks": 5, "impact": 93,
        "audience": "home offices, small clinics, and remote workers on shared routers",
        "pitch": "Lightweight Raspberry Pi / laptop scanner that fingerprints IoT devices, catches rogue MACs, detects unencrypted DNS leaks, and isolates risky ports.",
        "problem": "Smart TVs, cheap cameras, and neighbors on weak Wi-Fi silently expose home networks and work laptops without visible alerts.",
        "resumeHook": "a lightweight local-network intrusion & IoT port sentinel",
        "roles": ["Cybersecurity", "DevOps / Cloud Engineer", "Backend Developer"],
        "skills": ["python", "linux", "docker", "wireshark", "fastapi"], "tags": ["Cybersecurity", "Network defense"],
        "features": ["ARP & mDNS device fingerprinting", "New rogue-device instant alert", "Weak-port & plain-HTTP traffic audit", "One-click router blocklist export", "Weekly network hygiene score"],
        "stack": [["Python + Linux", "Captures local ARP/DNS metadata and port banners."], ["Wireshark / Scapy", "Flags suspicious outbound beacons."], ["Docker + FastAPI", "Runs cleanly on any laptop or Pi with web alerts."]],
    },
    {
        "id": "perm-guard", "title": "App & Browser Extension Permission Risk Auditor", "weeks": 4, "impact": 90,
        "audience": "everyday Chrome/Android users installing third-party tools",
        "pitch": "Inspects installed browser extensions and APK manifests to uncover silent clipboard snooping, tracker SDKs, and over-privileged background permissions.",
        "problem": "Harmless-looking PDF converters and coupon extensions quietly exfiltrate browsing history, session tokens, and clipboard passwords.",
        "resumeHook": "a static-and-behavioral permission auditor for browser extensions and mobile apps",
        "roles": ["Cybersecurity", "Frontend Developer", "Full-Stack Developer"],
        "skills": ["javascript", "typescript", "python", "react", "linux"], "tags": ["Cybersecurity", "Privacy"],
        "features": ["Manifest permission risk scorer", "Obfuscated network-beacon scanner", "Minimal-privilege alternative finder", "Privacy nutrition label generator", "Team allowlist policy export"],
        "stack": [["Python", "Parses extension manifests, ASTs, and APK permissions."], ["TypeScript + React", "Interactive risk-graph and privacy audit UI."]],
    },
    {
        "id": "kirana-forecast", "title": "Neighborhood Shop Stockout & Expiry Loss Analyzer", "weeks": 4, "impact": 87,
        "audience": "local grocers, pharmacies, and campus co-ops",
        "pitch": "Turns daily POS receipts into demand-spike forecasts, slow-moving expiry warnings, and supplier reorder quantities tuned to local holidays.",
        "problem": "Small neighborhood stores lose margin either by overstocking perishables that expire or running out of staples during local festivals.",
        "resumeHook": "a localized retail inventory & expiry-loss forecasting dashboard",
        "roles": ["Data Analysis", "Full-Stack Developer", "Backend Developer"],
        "skills": ["python", "sql", "pandas", "react", "postgresql"], "tags": ["Data Analysis", "Small business"],
        "features": ["POS receipt CSV/photo ingestion", "Holiday & payday demand spikes", "Expiry-risk markdown alerts", "Auto-generated supplier order sheet", "Dead-stock cash-tie-up report"],
        "stack": [["Python + pandas", "Forecasts SKU-level velocity and safety stock."], ["PostgreSQL", "Tracks batch expiry dates and margin impact."], ["React", "Simple daily reorder checklist for shopkeepers."]],
    },
    {
        "id": "zero-downtime-dr", "title": "Automated Disaster-Recovery & Backup Chaos Tester", "weeks": 5, "impact": 91,
        "audience": "small engineering teams and student startups running production DBs",
        "pitch": "Schedules nightly isolated backup restores, verifies row-level integrity checksums, and simulates region failovers so backups never fail silently.",
        "problem": "Teams think they have database backups until an actual outage reveals corrupted dumps or broken restore scripts.",
        "resumeHook": "an automated backup-verification and failover chaos pipeline",
        "roles": ["DevOps / Cloud Engineer", "Backend Developer", "Cybersecurity"],
        "skills": ["docker", "kubernetes", "aws", "linux", "postgresql"], "tags": ["DevOps", "Reliability"],
        "features": ["Automated ephemeral DB restore drills", "Checksum & schema drift verification", "Simulated pod/region kill chaos tests", "Mean-time-to-recovery dashboard", "Slack/Discord failure paging"],
        "stack": [["Docker + Kubernetes", "Spins up disposable restore sandboxes."], ["PostgreSQL + Linux", "Runs automated dump, restore, and checksum validation."], ["AWS", "Tests cross-region snapshot recovery."]],
    },
]


STACK_DESCRIPTIONS = {
    "python": "Core backend logic, data processing, and automation for {title}.",
    "javascript": "Client-side interactivity and browser logic for {title}.",
    "typescript": "Type-safe frontend and API contracts across {title}.",
    "react": "Interactive component UI for inputs, live state, and dashboards in {title}.",
    "node": "Event-driven JavaScript API server handling requests for {title}.",
    "express": "Lightweight HTTP routing and middleware layer for {title}.",
    "django": "Structured web backend, auth, and orchestration for {title}.",
    "flask": "Minimal Python microservice exposing {title} endpoints.",
    "fastapi": "High-speed typed REST API with automatic schema validation for {title}.",
    "postgresql": "Relational database with ACID transactions for {title} records.",
    "sql": "Structured querying and aggregations over {title} datasets.",
    "mongodb": "Flexible document storage for varied {title} payloads.",
    "firebase": "Real-time cloud sync, notifications, and auth for {title}.",
    "flutter": "Cross-platform mobile UI for Android and iOS users of {title}.",
    "tailwind": "Rapid responsive UI styling and accessible layout tokens for {title}.",
    "pandas": "Data cleaning, feature engineering, and cohort analysis in {title}.",
    "numpy": "Fast vectorized numerical computations powering {title}.",
    "scikit-learn": "Baseline ML classification, regression, and evaluation for {title}.",
    "tensorflow": "Deep learning model training and inference pipeline for {title}.",
    "pytorch": "Custom neural network modeling and experimentation for {title}.",
    "opencv": "Image preprocessing, edge detection, and frame analysis for {title}.",
    "nlp": "Text extraction, entity matching, and semantic scoring in {title}.",
    "llm": "Structured reasoning, summarization, and natural-language output for {title}.",
    "docker": "Reproducible container packaging for local dev and deployment of {title}.",
    "kubernetes": "Automated scaling, health checks, and rollout management for {title}.",
    "aws": "Cloud compute, object storage, and managed hosting for {title}.",
    "linux": "Server runtime, networking utilities, and process automation for {title}.",
    "wireshark": "Packet capture and protocol inspection for {title} traffic.",
    "tableau": "Interactive visual analytics and executive dashboards for {title}.",
    "powerbi": "Self-service business intelligence reports for {title} metrics.",
    "excel": "Spreadsheet modeling and quick audit exports for {title}.",
    "git": "Version control, branching, and CI workflow for {title}.",
}


# Generate a project-specific technical description for a chosen stack tool.
def _describe_tool(tool, title):
    tmpl = STACK_DESCRIPTIONS.get(tool.strip().lower())
    return tmpl.format(title=title) if tmpl else f"Implements the {tool} layer inside {title}."


# Parse JSON request body into a dict, returning {} when empty or None on invalid JSON.
def parse_json_body(request):
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
        return data if isinstance(data, dict) else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


# Return names of required fields that are missing or blank in a payload dict.
def missing_fields(data, required):
    return [k for k in required if not (data.get(k).strip() if isinstance(data.get(k), str) else data.get(k))]


# Create a signed 7-day JWT token for an authenticated or ephemeral guest user.
def make_token(user):
    payload = {
        "sub": user["id"], "email": user["email"], "name": user["name"],
        "is_guest": bool(user.get("is_guest")), "exp": int(time.time()) + 7 * 86400,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


# Extract and verify the Bearer JWT from the Authorization header, returning user info or None.
def verify_token(request):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        payload = jwt.decode(header.split(" ", 1)[1].strip(), settings.SECRET_KEY, algorithms=["HS256"])
        return {
            "id": payload["sub"], "email": payload["email"],
            "name": payload["name"], "is_guest": bool(payload.get("is_guest")),
        }
    except (jwt.PyJWTError, KeyError):
        return None


# Enforce allowed HTTP methods, optional JWT auth, and explicit Gemini error responses.
def api_route(methods=("GET",), auth=True):
    def decorator(view_fn):
        @wraps(view_fn)
        def wrapped(request, *args, **kwargs):
            if request.method not in methods:
                return JsonResponse({"error": "Method not allowed."}, status=405)
            if auth:
                user = verify_token(request)
                if not user:
                    return JsonResponse({"error": "Authentication required."}, status=401)
                request.user = user
            try:
                return view_fn(request, *args, **kwargs)
            except LLMError as exc:
                return JsonResponse({"error": str(exc), "source": "gemini_error"}, status=exc.status)
        return wrapped
    return decorator


# Extract plain text from an uploaded PDF/TXT file or JSON resume/text payload.
def extract_resume_text(request):
    upload = request.FILES.get("file")
    if upload:
        if upload.name.lower().endswith(".pdf"):
            reader = PdfReader(upload)
            return "\n".join((page.extract_text() or "").strip() for page in reader.pages).strip()
        return upload.read().decode("utf-8", errors="ignore").strip()
    data = parse_json_body(request) or {}
    return str(data.get("resume") or data.get("text") or "").strip()


# Match known technical skill keywords inside resume text using word boundaries.
def extract_skills(text):
    return [s for s in SKILL_KEYWORDS if re.search(rf"(^|[^a-z]){re.escape(s)}([^a-z+]|$)", text, re.I)]


# Return True when a Gemini error is a temporary overload/rate-limit (503/429) worth retrying.
def _is_transient_gemini_error(exc):
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    msg = str(exc).lower()
    return code in {429, 500, 502, 503, 504} or any(k in msg for k in ("503", "429", "unavailable", "resource_exhausted", "high demand", "overloaded"))


# Call Gemini with transient 503/429 retry + fallback models; raise LLMError on failure when configured.
def call_llm_json(prompt, fallback_fn, temperature=0.9):
    api_key = getattr(settings, "GEMINI_API_KEY", "")
    if not api_key:
        logger.warning("GEMINI_API_KEY is not set; returning local fallback output.")
        return fallback_fn(), "fallback"
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
    except Exception as exc:
        logger.exception("Gemini client initialization failed: %s", exc)
        raise LLMError(f"Gemini API failed: {exc}", status=502) from exc
    primary = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
    fallbacks = getattr(settings, "GEMINI_FALLBACK_MODELS", ["gemini-2.5-flash-lite", "gemini-2.0-flash"])
    models = list(dict.fromkeys([primary, *fallbacks]))
    last_exc = None
    for model_name in models:
        for attempt in range(2):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={"response_mime_type": "application/json", "temperature": temperature},
                )
                raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip())
                return json.loads(raw), "gemini"
            except Exception as exc:
                last_exc = exc
                if not _is_transient_gemini_error(exc):
                    logger.exception("Gemini API call failed (%s): %s", model_name, exc)
                    raise LLMError(f"Gemini API failed: {exc}", status=502) from exc
                wait = 0.5 * (2 ** attempt) + random.uniform(0, 0.2)
                logger.warning("Gemini transient error on %s (attempt %d): %s; retrying in %.2fs", model_name, attempt + 1, exc, wait)
                time.sleep(wait)
    logger.exception("Gemini API unavailable across all fallback models: %s", last_exc)
    raise LLMError("Gemini is experiencing high demand (503 UNAVAILABLE). Please retry in a few seconds.", status=503) from last_exc


# Normalize request form aliases into a consistent profile dictionary.
def normalize_profile(form):
    resume = str(form.get("resume") or form.get("resume_text") or "").strip()
    pref_stack = [str(s).strip() for s in (form.get("preferredStack") or form.get("preferred_stack") or []) if str(s).strip()]
    return {
        **form,
        "resume": resume,
        "role": str(form.get("role") or form.get("target_role") or "").strip(),
        "domain": str(form.get("domain") or "General / Any").strip(),
        "targetCompany": str(form.get("targetCompany") or form.get("target_company") or "Startup / Product").strip(),
        "skills": extract_skills(resume),
        "preferredStack": pref_stack,
    }


# Compute deterministic 0-100 rubric sub-scores, matched skills/stack, and fit reason.
def compute_alignment_score(idea, profile):
    idea_skills = [s.lower() for s in (idea.get("skills") or ["python"])]
    cv_skills = set(profile.get("skills") or [])
    pref_stack = [s.lower() for s in (profile.get("preferredStack") or [])]
    combined = cv_skills | set(pref_stack)
    reused = [s for s in idea_skills if s in combined]
    missing = [s for s in idea_skills if s not in combined]
    matched_stack = [s for s in pref_stack if s in idea_skills or any(s in row[0].lower() for row in idea.get("stack", []))]
    role = (profile.get("role") or "").strip()
    domain = (profile.get("domain") or "").strip()
    role_tokens = {w for w in re.findall(r"[a-z]+", role.lower()) if len(w) > 2}
    domain_tokens = {w for w in re.findall(r"[a-z]+", domain.lower()) if len(w) > 2 and w not in {"and", "any", "general"}}
    idea_blob = " ".join([*(idea.get("roles") or []), *(idea.get("tags") or []), idea.get("title", ""), idea.get("pitch", ""), idea.get("problem", "")]).lower()
    exact_role = role in (idea.get("roles") or [])
    partial_role = bool(role_tokens and any(w in idea_blob for w in role_tokens))
    domain_match = bool(domain_tokens and any(w in idea_blob for w in domain_tokens))
    target_weeks = TIMELINE_WEEKS.get(profile.get("timeline"), 4)
    clamp = lambda v, lo, hi: max(lo, min(hi, round(v)))
    stack_bonus = 12 if matched_stack else 0
    domain_bonus = 10 if domain_match else 0
    metrics = {
        "skill": clamp(28 + (len(reused) / len(idea_skills)) * 64 + stack_bonus, 0, 100),
        "role": clamp((96 if exact_role else (82 if partial_role else 46)) + domain_bonus, 0, 99),
        "feasibility": clamp(100 - max(0, idea.get("weeks", 4) - target_weeks) * 9 - len(missing) * 4, 35, 98),
        "impact": clamp(idea.get("impact", 84), 40, 99),
    }
    overall = round(sum(metrics[r["key"]] * r["weight"] for r in RUBRIC))
    fit_parts = [f"Targets {role}" + (f" in {domain}" if domain and "general" not in domain.lower() else "") if exact_role or partial_role else f"Builds {idea.get('tags', ['real-world'])[0]} depth"]
    if matched_stack:
        fit_parts.append(f"uses your chosen stack ({', '.join(matched_stack)})")
    elif reused:
        fit_parts.append(f"reuses {', '.join(reused)} from your CV")
    return {
        "metrics": metrics, "overall": overall, "domainMatch": domain_match,
        "reusedSkills": reused, "missingSkills": missing, "matchedStack": matched_stack,
        "fitReason": " and ".join(fit_parts) + ".",
    }


# Merge user-selected preferred tech stack tools into an idea's stack list with distinct roles.
def _merge_preferred_stack(idea, pref_stack):
    if not pref_stack:
        return idea
    title = idea.get("title", "this project")
    existing = " ".join(row[0].lower() for row in idea.get("stack", []))
    extras = [[s.upper() if len(s) <= 3 else s.title(), _describe_tool(s, title)] for s in pref_stack if s.lower() not in existing]
    skills = list(dict.fromkeys([*(idea.get("skills") or []), *(s.lower() for s in pref_stack)]))
    return {**idea, "skills": skills, "stack": [*(idea.get("stack") or []), *extras[:4]]}


# Generate and rank 5 profile-, domain-, and company-tailored project ideas while excluding prior titles.
def generate_ideas(form):
    profile = normalize_profile(form)
    pref_stack = profile["preferredStack"]
    exclude_ids = set(form.get("excludeIds") or [])
    excluded_titles = [str(t).strip() for t in (form.get("excluded_titles") or form.get("excludedTitles") or []) if str(t).strip()]
    excluded_norm = {t.lower() for t in excluded_titles}
    shuffle = bool(form.get("shuffle"))
    prompt = (
        f"You are a senior engineering mentor. Generate 5 original, challenging portfolio project ideas as JSON "
        f"{{\"ideas\": [...]}}.\n"
        f"Candidate Profile:\n"
        f"- Resume summary & text: {profile['resume'][:1800]}\n"
        f"- Parsed resume skills: {profile['skills']}\n"
        f"- Target role: {profile['role']}\n"
        f"- Domain / industry: {profile['domain']}\n"
        f"- Target company / company type: {profile['targetCompany']}\n"
        f"- Experience level: {profile.get('level')}\n"
        f"- Time available: {profile.get('timeline')}\n"
        f"- Preferred tech stack: {pref_stack}\n"
        f"- Excluded titles (strictly forbidden to repeat): {excluded_titles}\n\n"
        f"Strict Rules:\n"
        f"Every project idea MUST be specifically tailored to the candidate's target role, domain, and resume gaps. "
        f"Do NOT return generic ideas like 'Student Budget Dashboard', 'Resume Keyword Gap Analyzer', 'To-Do App', or 'Weather App' unless strictly relevant. "
        f"Each idea must solve a realistic problem inside the user's chosen domain and match what {profile['targetCompany']} evaluates.\n"
        f"Each item in 'ideas' must have keys: id, title, weeks (int), impact (84-98), audience, pitch, problem, "
        f"resumeHook, roles (list), skills (lowercase list), tags (2 strings), features (5 strings), stack (list of [tool, unique_reason])."
    )
    raw, source = call_llm_json(prompt, lambda: {"ideas": IDEAS}, temperature=0.9)
    candidates = raw.get("ideas") if isinstance(raw, dict) else raw
    filtered = [i for i in (candidates or []) if str(i.get("title", "")).strip().lower() not in excluded_norm]
    if not filtered:
        filtered = list(IDEAS)
    scored = []
    for idea in filtered:
        enriched = _merge_preferred_stack(idea, pref_stack)
        score = compute_alignment_score(enriched, profile)
        novelty_penalty = -20 if (shuffle and enriched.get("id") in exclude_ids) else 0
        jitter = random.randint(0, 4) if shuffle else 0
        scored.append(({**enriched, **score}, score["overall"] + novelty_penalty + jitter))
    scored.sort(key=lambda pair: (pair[0]["domainMatch"], pair[0]["metrics"]["role"] >= 80, pair[1]), reverse=True)
    return profile["skills"], [pair[0] for pair in scored[:5]], source


# Build a full 5-tab project blueprint from an idea (preset or user-authored) and user profile.
def generate_blueprint(idea, form):
    profile = normalize_profile(form)
    pref_stack = profile["preferredStack"] or [str(s).strip() for s in (idea.get("skills") or []) if str(s).strip()]
    profile["preferredStack"] = pref_stack
    enriched = _merge_preferred_stack(idea, pref_stack)
    score = compute_alignment_score(enriched, profile)
    weeks = TIMELINE_WEEKS.get(profile.get("timeline"), 4)
    title = enriched["title"]
    reused, missing = score["reusedSkills"], score["missingSkills"]

    def phase_label(i):
        start = (i * weeks) // len(PHASES) + 1
        end = max(start, math.ceil(((i + 1) * weeks) / len(PHASES)))
        return f"Week {end}" if start == end else f"Weeks {start}–{end}"

    raw_stack = enriched.get("stack") or [[s.upper() if len(s) <= 3 else s.title(), _describe_tool(s, title)] for s in (pref_stack or ["Python", "React"])]
    stack_rows = [[row[0], row[1] if (len(row) > 1 and row[1] and "Selected by you" not in row[1]) else _describe_tool(row[0], title)] for row in raw_stack]
    stack_summary = ", ".join(r[0] for r in stack_rows[:3])
    problem_text = (enriched.get("problem") or "").strip() or f"Users lack a focused tool to solve {title} cleanly."
    raw_pitch = (enriched.get("pitch") or "").strip()
    solution_text = (
        raw_pitch if (raw_pitch and raw_pitch.lower() != problem_text.lower())
        else f"Build {title} using {stack_summary} to turn manual steps into an end-to-end {profile['role'] or 'software'} workflow with real-time analysis, clear outputs, and shareable reports."
    )
    features = enriched.get("features") or [
        f"Structured input & validation pipeline for {title}",
        f"Core {stack_rows[0][0]} processing engine solving the primary user workflow",
        f"Interactive results dashboard built with {stack_rows[-1][0]}",
        "Saved history, edge-case alerts, and PDF/Markdown export",
        "Automated tests, containerization, and live deployment",
    ]
    fallback_sections = {
        "overview": [
            {"label": "The problem", "text": problem_text},
            {"label": "Your solution", "text": solution_text},
            {"label": "Why it fits you", "text": f"Aimed at a {profile['role']} role in {profile['domain']} ({profile['targetCompany']}), reusing {', '.join(reused) or 'your fundamentals'}."},
            {"label": "Skills to pick up", "text": ", ".join(missing) or "None — you already have every core skill, so aim for the stretch features"},
        ],
        "features": [{"label": "Core" if i < 3 else "Stretch", "text": t} for i, t in enumerate(features)],
        "stack": [{"label": item[0], "text": item[1]} for item in stack_rows],
        "roadmap": [{"label": phase_label(i), "text": text} for i, text in enumerate(PHASES)],
        "resume": [
            {"label": "", "text": f"Designed and built {title}, {enriched.get('resumeHook', 'an end-to-end real-world solution')}, using {stack_summary}."},
            {"label": "", "text": f"Implemented {' and '.join(f.lower() for f in features[:2])}, documented with setup steps and screenshots."},
            {"label": "", "text": f"Deployed the project publicly and validated it with {enriched.get('audience', 'real users')} to prioritize improvements."},
        ],
    }
    prompt = (
        f"Generate a tailored software project blueprint as JSON with top-level key 'sections' containing "
        f"overview (4 items: labels 'The problem', 'Your solution', 'Why it fits you', 'Skills to pick up'), "
        f"features (5 items: first 3 label 'Core', last 2 label 'Stretch'), "
        f"stack (1 item per tool with label=tool name and text=a UNIQUE 1-sentence technical role for that tool in '{title}' — never repeat descriptions), "
        f"roadmap (5 week-by-week items tailored to '{title}' across {weeks} weeks), and "
        f"resume (3 bullet items with label='' and quantified impact). "
        f"Rules: 'The problem' must explain the human pain point; 'Your solution' must describe the concrete technical architecture & user flow (DO NOT repeat the problem text). "
        f"Project title: '{title}'. User problem statement: '{problem_text}'. Proposed solution/pitch: '{raw_pitch}'. "
        f"Target role: '{profile['role']}', domain: '{profile['domain']}', targetCompany: '{profile['targetCompany']}', "
        f"level: '{profile.get('level')}', timeline: '{profile.get('timeline')}', preferredStack: {pref_stack}, cvSkills: {profile['skills']}."
    )
    ai, _ = call_llm_json(prompt, lambda: {"sections": fallback_sections}, temperature=0.7)
    sections = {k: ai.get("sections", {}).get(k) or fallback_sections[k] for k in fallback_sections}
    return {
        "id": uuid.uuid4().hex[:8], "title": title, "pitch": solution_text,
        "tags": list(dict.fromkeys([*(enriched.get("tags") or ["Custom build"]), profile.get("timeline", "1 month")])),
        "author": profile.get("name", ""), **score, "sections": sections,
    }


CLARIFY_MSG = "I didn't quite catch that — try asking about your features, tech stack, timeline, deployment, or interview pitch."


# Reject empty text, <2-char inputs, or keyboard-mash gibberish before calling Gemini.
def is_meaningful_input(text):
    cleaned = (text or "").strip()
    if len(cleaned) < 2 or not re.search(r"[a-zA-Z]{2}", cleaned):
        return False
    for tok in cleaned.split():
        alpha = re.sub(r"[^a-z]", "", tok.lower())
        if len(alpha) >= 12 and (
            len(alpha) >= 18
            or sum(c in "aeiouy" for c in alpha) / len(alpha) < 0.25
            or bool(re.search(r"[bcdfghjklmnpqrstvwxz]{4,}|(.)\1{2,}", alpha))
        ):
            return False
    return True


# Answer a follow-up question about a saved blueprint using Gemini or deterministic rule matching.
def build_chat_reply(question, bp):
    if not is_meaningful_input(question):
        return CLARIFY_MSG
    fmt = lambda items: " • ".join(f"{i['label']}: {i['text']}" if i.get("label") else i["text"] for i in items)
    sec = bp.get("sections", {})
    rules = [
        (r"first|start|mvp|scope|begin", lambda: f"Start with the core features only: {fmt([f for f in sec.get('features', []) if f.get('label') == 'Core'])}. Ship those before any stretch goals."),
        (r"learn|skill|gap|missing|beginner|hard|difficult", lambda: f"{sec.get('overview', [{}]*4)[3].get('text', 'Pick up missing tools step by step')}. Learn each one just in time — right before the roadmap step that needs it."),
        (r"stack|tech|tool|framework|language", lambda: f"Your stack: {fmt(sec.get('stack', []))}"),
        (r"time|week|long|deadline|schedule|roadmap", lambda: f"Here is your plan: {fmt(sec.get('roadmap', []))}"),
        (r"deploy|host|live|publish", lambda: "Deploy the frontend to Vercel and any API to a free tier like Render or Railway. Put the live link at the top of your README and resume."),
        (r"resume|interview|explain|pitch|cv|recruiter", lambda: f"Lead with: “{sec.get('resume', [{}])[0].get('text', bp['title'])}” Then explain one hard problem you solved and what you would improve next."),
    ]
    fallback = lambda: {"reply": next((fn() for pat, fn in rules if re.search(pat, question, re.I)), f"Good question. For “{bp['title']}”, try asking about what to build first, skills to learn, the tech stack, your timeline, deployment, or how to pitch it in an interview.")}
    prompt = (
        f"Answer concisely as a senior mentor in JSON {{\"reply\": str}} for blueprint '{bp['title']}'. "
        f"If the user's message is gibberish, unclear, or unrelated to the project, do NOT invent technical advice. "
        f"Politely ask them to clarify what they'd like to know about the project. "
        f"When breaking down timelines or weeks, make sure the individual phases sum up accurately to the total duration you state. "
        f"Context: {json.dumps(sec)[:1500]}. Question: {question}"
    )
    res, _ = call_llm_json(prompt, fallback, temperature=0.7)
    return res.get("reply") or fallback()["reply"]


# Answer follow-up comparison questions across the user's suggested ideas on the Ideas page.
def build_ideas_chat_reply(question, ideas, form):
    if not is_meaningful_input(question):
        return CLARIFY_MSG
    if not ideas:
        return "Generate or shuffle ideas first so I can compare them for your resume and goal."
    ranked = sorted(ideas, key=lambda i: i.get("overall", 0), reverse=True)
    top, runner = ranked[0], ranked[1] if len(ranked) > 1 else ranked[0]
    summary = "; ".join(f"{idx+1}. {i['title']} ({i.get('overall', 0)}% fit, ~{i.get('weeks', 4)}w — {i.get('fitReason', '')})" for idx, i in enumerate(ranked[:5]))
    rules = [
        (r"best|top|recommend|pick|which|should|fit", lambda: f"Top recommendation: **{top['title']}** ({top.get('overall')}% fit). {top.get('fitReason', '')} Runner-up: **{runner['title']}** ({runner.get('overall')}% fit) if you want more {', '.join(runner.get('tags', ['variety']))}."),
        (r"compare|diff|vs|versus|between", lambda: f"Comparing top picks for {form.get('role', 'your goal')}: {summary}"),
        (r"time|week|fast|quick|deadline|short|90", lambda: f"Fastest to ship for your '{form.get('timeline')}' window: **{min(ranked, key=lambda x: x.get('weeks', 4))['title']}** (~{min(ranked, key=lambda x: x.get('weeks', 4)).get('weeks', 4)} weeks)."),
        (r"stack|tech|skill|learn|cv|resume", lambda: f"Best stack overlap: **{top['title']}** reuses {', '.join(top.get('reusedSkills', [])) or 'core tools'} and adds {', '.join(top.get('missingSkills', [])) or 'depth in your current stack'}."),
    ]
    fallback = lambda: {"reply": next((fn() for pat, fn in rules if re.search(pat, question, re.I)), f"Here's how your options compare: {summary}")}
    prompt = (
        f"Compare these ideas concisely in JSON {{\"reply\": str}} for role={form.get('role')}, domain={form.get('domain')}, "
        f"company={form.get('targetCompany')}, stack={form.get('preferredStack')}. "
        f"If the user's message is gibberish, unclear, or unrelated to the project, do NOT invent technical advice. "
        f"Politely ask them to clarify what they'd like to know about the project. "
        f"Ideas: {summary}. Question: {question}"
    )
    res, _ = call_llm_json(prompt, fallback, temperature=0.7)
    return res.get("reply") or fallback()["reply"]


# Render a blueprint object into a downloadable Markdown README document.
def export_blueprint_markdown(bp):
    tabs = [("overview", "Overview"), ("features", "Features"), ("stack", "Tech stack"), ("roadmap", "Roadmap"), ("resume", "Resume bullets")]
    lines = [f"# {bp['title']}", "", f"> {bp.get('pitch', '')}", "", f"**Alignment score:** {bp.get('overall', 0)}/100", ""]
    lines += [f"- {r['label']}: {bp.get('metrics', {}).get(r['key'], 0)}/100" for r in RUBRIC] + [""]
    for tab_id, label in tabs:
        lines += [f"## {label}", ""]
        lines += [f"- {'**' + i['label'] + ':** ' if i.get('label') else ''}{i['text']}" for i in bp.get("sections", {}).get(tab_id, [])] + [""]
    author_note = f" for {bp['author']}" if bp.get("author") else ""
    return "\n".join([*lines, "---", f"_Blueprint generated with HireBuild{author_note}._"])
