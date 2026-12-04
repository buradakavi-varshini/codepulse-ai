from datetime import datetime, timedelta
import os, random, json, re, time, html
from urllib.request import Request as URLRequest, urlopen
from urllib.error import HTTPError, URLError

from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from dotenv import load_dotenv

import firebase_admin
from firebase_admin import credentials, auth as firebase_auth, firestore

from google import genai

# ── Load environment variables from .env ──
load_dotenv()

# ── FastAPI app + CORS (allows your frontend to call this backend) ──
app = FastAPI(title="CodePulse AI Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # tighten this to your real frontend URL before deploying
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Firebase Admin SDK (verifies the login token sent from the frontend) ──
firebase_private_key = os.getenv("FIREBASE_PRIVATE_KEY")
firebase_client_email = os.getenv("FIREBASE_CLIENT_EMAIL")
firebase_project_id = os.getenv("FIREBASE_PROJECT_ID")

if firebase_private_key and firebase_client_email and firebase_project_id:
    cred = credentials.Certificate({
        "type": "service_account",
        "project_id": firebase_project_id,
        "private_key": firebase_private_key.replace("\\n", "\n"),
        "client_email": firebase_client_email,
        "token_uri": "https://oauth2.googleapis.com/token",
    })
else:
    cred = credentials.Certificate("serviceAccountKey.json")

firebase_admin.initialize_app(cred)

# ── Firestore (stores per-user activity history for Progress Tracking) ──
db = firestore.client()

def log_activity(uid: str, tool: str, language: str = None, score: int = None, topics: list = None):
    """Writes one activity record to Firestore. Never raises — a logging failure
    should never break the actual AI response the user is waiting on."""
    try:
        db.collection("users").document(uid).collection("history").add({
            "tool": tool,
            "language": language,
            "score": score,
            "topics": topics or [],
            "timestamp": firestore.SERVER_TIMESTAMP,
        })
    except Exception as e:
        print(f"[progress-log] failed to write activity for {uid}: {e}")

def verify_token(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    token = authorization.split(" ")[1]
    try:
        return firebase_auth.verify_id_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired login token")

# ── Gemini AI setup ──
# Note: gemini-1.5-flash was fully shut down by Google (requests now 404).
# Using gemini-2.5-flash — stable and cost-efficient. Swap to "gemini-3-flash"
# or "gemini-3.5-flash" for stronger coding quality at a higher per-token cost.
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
GEMINI_MODEL = "gemini-2.5-flash"

def call_gemini_json(prompt: str) -> dict:
    """Calls Gemini and parses its response as JSON, stripping markdown fences if present.

    Retries on transient overload errors (Gemini returns 503 UNAVAILABLE when
    a model is briefly over capacity — this has nothing to do with the
    request itself, so retrying a couple of times with a short backoff
    clears it most of the time instead of failing the user's request outright."""
    max_retries = 3
    last_error = None
    for attempt in range(max_retries):
        try:
            response = gemini_client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
            text = response.text.strip()
            text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
            return json.loads(text)
        except json.JSONDecodeError:
            raise HTTPException(status_code=500, detail="AI returned a response that wasn't valid JSON")
        except Exception as e:
            last_error = e
            is_transient = "UNAVAILABLE" in str(e) or "503" in str(e) or "overloaded" in str(e).lower()
            if is_transient and attempt < max_retries - 1:
                time.sleep(1.5 * (attempt + 1))  # 1.5s, then 3s
                continue
            raise HTTPException(status_code=500, detail=f"AI request failed: {str(last_error)}")

# ══════════════════════════════════════════
#  AI CODE TOOLS  (/review, /bugs, /explain)
# ══════════════════════════════════════════

class CodeRequest(BaseModel):
    code: str
    language: str

class ExplainRequest(BaseModel):
    code: str
    language: str
    mode: str  # beginner | intermediate | interview

@app.post("/review")
def review_code(req: CodeRequest, user=Depends(verify_token)):
    prompt = f"""You are an expert code reviewer. Analyze this {req.language} code and respond with ONLY valid JSON (no markdown fences, no text outside the JSON) in exactly this structure:

{{
  "score": <integer 0-100>,
  "summary": "<2-3 sentence overview of the code quality>",
  "good_parts": ["<thing done well>"],
  "bugs": ["<bug found, if any>"],
  "security": ["<security issue, if any>"],
  "performance": ["<performance issue, if any>"],
  "improvements": ["<suggested improvement>"],
  "topics": ["<short topic/concept tag this code touches on, e.g. 'recursion', 'pointers', 'async/await'>"]
}}

Use empty arrays for categories with nothing to report. "topics" should always have 1-4 tags identifying the core concepts in this code, used to track the learner's strengths and weaknesses over time.

Code:
{req.code}"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "review", req.language, score=result.get("score"), topics=result.get("topics"))
    return result

@app.post("/bugs")
def detect_bugs(req: CodeRequest, user=Depends(verify_token)):
    prompt = f"""You are a bug-detection assistant. Analyze this {req.language} code and respond with ONLY valid JSON in exactly this structure:

{{
  "total_bugs": <integer>,
  "severity": "<low|medium|high|critical>",
  "bugs": [
    {{"line": <line number>, "type": "<bug category>", "description": "<what's wrong>", "fix": "<how to fix it>"}}
  ],
  "fixed_code": "<full corrected code as a string, or empty string if no bugs>",
  "topics": ["<short topic/concept tag related to the bug types found, e.g. 'off-by-one', 'null-checks', 'scope'>"]
}}

If there are no bugs: total_bugs is 0, severity is "low", bugs is [], fixed_code is "", topics is [].

Code:
{req.code}"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "bugs", req.language, score=None, topics=result.get("topics"))
    return result

@app.post("/explain")
def explain_code(req: ExplainRequest, user=Depends(verify_token)):
    prompt = f"""You are a coding mentor explaining code to a student at a "{req.mode}" level.
Explain this {req.language} code and respond with ONLY valid JSON in exactly this structure:

{{
  "overview": "<plain-language summary of what the code does>",
  "line_by_line": [
    {{"line": "<the actual line of code>", "explanation": "<what it does, at a {req.mode} level>"}}
  ],
  "key_concepts": ["<concept the learner should know>"],
  "interview_tips": ["<tip relevant if this came up in an interview>"]
}}

Code:
{req.code}"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "explain", req.language, score=None, topics=result.get("key_concepts"))
    return result

# ══════════════════════════════════════════
#  NEW AI TOOLS  (/complexity, /convert, /interview, /practice, /roadmap)
# ══════════════════════════════════════════

class ComplexityRequest(BaseModel):
    code: str
    language: str

@app.post("/complexity")
def analyze_complexity(req: ComplexityRequest, user=Depends(verify_token)):
    prompt = f"""You are an algorithm complexity analyst. Analyze this {req.language} code and respond with ONLY valid JSON in exactly this structure:

{{
  "time_complexity": "<Big-O notation, e.g. 'O(n log n)'>",
  "space_complexity": "<Big-O notation, e.g. 'O(n)'>",
  "explanation": "<plain-language explanation of why, referencing the actual loops/recursion/data structures used>",
  "bottlenecks": ["<specific line or operation that drives the complexity, if any>"],
  "optimization_tips": ["<concrete way to improve the time or space complexity, if possible>"],
  "topics": ["<short concept tag, e.g. 'nested-loops', 'recursion', 'hashmap-lookup'>"]
}}

Code:
{req.code}"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "complexity", req.language, score=None, topics=result.get("topics"))
    return result

class ConvertRequest(BaseModel):
    code: str
    source_language: str
    target_language: str  # one of: c, python, java, c++, javascript

@app.post("/convert")
def convert_code(req: ConvertRequest, user=Depends(verify_token)):
    prompt = f"""You are a code translation expert. Convert this {req.source_language} code into idiomatic {req.target_language}, preserving behavior exactly. Respond with ONLY valid JSON in exactly this structure:

{{
  "converted_code": "<the full converted code as a string>",
  "notes": ["<important difference or caveat in the translation, if any>"],
  "unsupported": ["<anything in the original that couldn't be translated directly, if any>"]
}}

Use empty arrays for categories with nothing to report.

Original {req.source_language} code:
{req.code}"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "convert", req.source_language, score=None,
                 topics=[f"{req.source_language}->{req.target_language}"])
    return result

class InterviewRequest(BaseModel):
    code: str
    language: str

@app.post("/interview")
def generate_interview(req: InterviewRequest, user=Depends(verify_token)):
    prompt = f"""You are a technical interviewer. Based on this {req.language} code, generate likely interview questions an interviewer would ask about it, along with strong sample answers. Respond with ONLY valid JSON in exactly this structure:

{{
  "questions": [
    {{"question": "<interview question about this code, its approach, complexity, or edge cases>", "sample_answer": "<a strong, concise answer>", "difficulty": "<easy|medium|hard>"}}
  ],
  "follow_up_challenges": ["<a way the interviewer might extend or twist this problem>"],
  "topics": ["<short concept tag this code/interview would test, e.g. 'two-pointers', 'dynamic-programming'>"]
}}

Generate 4-6 questions ranging across difficulty levels.

Code:
{req.code}"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "interview", req.language, score=None, topics=result.get("topics"))
    return result

class PracticeRequest(BaseModel):
    language: str
    manual_topic: str = ""  # optional: user-typed topic to target directly

def get_weak_topics(uid: str, limit: int = 50) -> list:
    """Pulls topic tags from the user's recent history in Firestore and
    returns the most frequently-occurring ones (their weak/recurring areas)."""
    try:
        docs = (
            db.collection("users").document(uid).collection("history")
            .order_by("timestamp", direction=firestore.Query.DESCENDING)
            .limit(limit).stream()
        )
        counts = {}
        for doc in docs:
            for t in (doc.to_dict().get("topics") or []):
                counts[t] = counts.get(t, 0) + 1
        return [t for t, _ in sorted(counts.items(), key=lambda x: -x[1])]
    except Exception as e:
        print(f"[weak-topics] failed to read history for {uid}: {e}")
        return []

@app.post("/practice")
def generate_practice(req: PracticeRequest, user=Depends(verify_token)):
    weak_topics = get_weak_topics(user["uid"])[:5]
    if req.manual_topic.strip():
        weak_topics = [req.manual_topic.strip()] + weak_topics

    if not weak_topics:
        topic_line = "The learner has no recorded history yet — generate a well-rounded mix of common fundamentals."
    else:
        topic_line = f"Focus questions on these areas the learner has struggled with or used most: {', '.join(weak_topics)}."

    prompt = f"""You are a coding practice question generator for a student learning {req.language}. {topic_line}
Respond with ONLY valid JSON in exactly this structure:

{{
  "questions": [
    {{"title": "<short challenge title>", "topic": "<concept it targets>", "difficulty": "<easy|medium|hard>", "prompt": "<the full practice question/challenge description>"}}
  ]
}}

Generate 5 questions, ordered easy to hard.
"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "practice", req.language, score=None, topics=weak_topics[:5])
    result["targeted_topics"] = weak_topics
    return result

@app.post("/roadmap")
def generate_roadmap(user=Depends(verify_token)):
    weak_topics = get_weak_topics(user["uid"])
    if not weak_topics:
        topic_line = "The learner has no recorded activity yet — create a solid general-purpose beginner-to-intermediate roadmap."
    else:
        topic_line = f"Their recurring weak/frequent areas, from most to least frequent: {', '.join(weak_topics)}."

    prompt = f"""You are a personalized learning coach. {topic_line}
Create a study roadmap. Respond with ONLY valid JSON in exactly this structure:

{{
  "strengths": ["<area the learner seems comfortable with, or 'Not enough data yet' if none>"],
  "weaknesses": ["<area the learner should focus on>"],
  "roadmap": [
    {{"stage": "<short stage name, e.g. 'Week 1-2'>", "focus": "<topic to study>", "goal": "<what mastering this unlocks>"}}
  ]
}}

Create 4-6 roadmap stages, ordered logically (foundational topics first).
"""
    result = call_gemini_json(prompt)
    log_activity(user["uid"], "roadmap", None, score=None, topics=weak_topics[:5])
    return result

# ══════════════════════════════════════════
#  PROGRESS TRACKING  (/progress)
# ══════════════════════════════════════════

@app.get("/progress")
def get_progress(user=Depends(verify_token)):
    try:
        docs = list(
            db.collection("users").document(user["uid"]).collection("history")
            .order_by("timestamp", direction=firestore.Query.DESCENDING)
            .limit(200).stream()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not load progress: {str(e)}")

    entries = [doc.to_dict() for doc in docs]

    # Tool usage counts
    tool_counts = {}
    topic_counts = {}
    scores = []
    days_active = set()

    for e in entries:
        tool_counts[e.get("tool", "unknown")] = tool_counts.get(e.get("tool", "unknown"), 0) + 1
        for t in (e.get("topics") or []):
            topic_counts[t] = topic_counts.get(t, 0) + 1
        if e.get("score") is not None:
            scores.append(e["score"])
        ts = e.get("timestamp")
        if ts:
            days_active.add(ts.date().isoformat() if hasattr(ts, "date") else str(ts)[:10])

    # Coding streak: consecutive days up to today with activity
    streak = 0
    cursor = datetime.utcnow().date()
    active_days_set = set(days_active)
    while cursor.isoformat() in active_days_set:
        streak += 1
        cursor -= timedelta(days=1)

    weak_topics = sorted(topic_counts.items(), key=lambda x: -x[1])[:5]

    badges = []
    total_activity = len(entries)
    if total_activity >= 1:
        badges.append({"name": "First Steps", "description": "Used your first AI tool"})
    if total_activity >= 10:
        badges.append({"name": "Getting Serious", "description": "10 AI tool sessions completed"})
    if total_activity >= 50:
        badges.append({"name": "Code Veteran", "description": "50 AI tool sessions completed"})
    if streak >= 3:
        badges.append({"name": "On a Roll", "description": "3-day coding streak"})
    if streak >= 7:
        badges.append({"name": "Week Warrior", "description": "7-day coding streak"})
    dsa_topics_done = tool_counts.get("dsa_roadmap", 0)
    if dsa_topics_done >= 1:
        badges.append({"name": "Roadmap Starter", "description": "Checked off your first DSA topic"})
    if dsa_topics_done >= 20:
        badges.append({"name": "DSA Grinder", "description": "20 DSA roadmap topics completed"})

    return {
        "total_sessions": total_activity,
        "coding_streak": streak,
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
        "tool_usage": tool_counts,
        "weak_topics": [{"topic": t, "count": c} for t, c in weak_topics],
        "badges": badges,
        "recent_history": [
            {
                "tool": e.get("tool"),
                "language": e.get("language"),
                "score": e.get("score"),
                "topics": e.get("topics"),
                "timestamp": e["timestamp"].isoformat() if e.get("timestamp") and hasattr(e["timestamp"], "isoformat") else None,
            }
            for e in entries[:20]
        ],
    }

# ══════════════════════════════════════════
#  DSA ROADMAP PROGRESS  (/dsa-progress)
# ══════════════════════════════════════════

class DsaProgressUpdate(BaseModel):
    language: str
    topic_id: str
    completed: bool

@app.get("/dsa-progress/{language}")
def get_dsa_progress(language: str, user=Depends(verify_token)):
    """Returns the list of topic_ids the user has checked off for this
    language's DSA roadmap. Empty list if they haven't started it yet."""
    try:
        doc = (
            db.collection("users").document(user["uid"])
            .collection("dsa_progress").document(language).get()
        )
        completed_topics = doc.to_dict().get("completed_topics", []) if doc.exists else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not load DSA progress: {str(e)}")
    return {"language": language, "completed_topics": completed_topics}

@app.post("/dsa-progress")
def update_dsa_progress(req: DsaProgressUpdate, user=Depends(verify_token)):
    """Checks/unchecks a single DSA roadmap topic for one language. Uses
    Firestore's ArrayUnion/ArrayRemove so concurrent checkbox clicks (e.g.
    two tabs) never overwrite each other's progress."""
    ref = (
        db.collection("users").document(user["uid"])
        .collection("dsa_progress").document(req.language)
    )
    try:
        if req.completed:
            ref.set({"completed_topics": firestore.ArrayUnion([req.topic_id])}, merge=True)
            # Completing a topic also counts as activity, so it feeds the
            # main Progress Tracking screen's streak/session/badge logic.
            log_activity(user["uid"], "dsa_roadmap", req.language, score=None, topics=[req.topic_id])
        else:
            ref.set({"completed_topics": firestore.ArrayRemove([req.topic_id])}, merge=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not save DSA progress: {str(e)}")
    return {"status": "ok"}

# ══════════════════════════════════════════
#  PUBLIC DEMO (no login required)
# ══════════════════════════════════════════

DEMO_RATE_LIMIT = {}
DEMO_MAX_REQUESTS = 5
DEMO_WINDOW_SECONDS = 3600
DEMO_MAX_CODE_LENGTH = 600

def cleanup_demo_rate_limit():
    """Removes IPs whose request history has fully aged out of the rate-limit window.
    Without this, every unique visitor's IP sits in memory forever, even if they
    only ever made one request an hour ago and never came back."""
    now = time.time()
    stale_ips = [
        ip for ip, timestamps in DEMO_RATE_LIMIT.items()
        if not any(now - t < DEMO_WINDOW_SECONDS for t in timestamps)
    ]
    for ip in stale_ips:
        del DEMO_RATE_LIMIT[ip]

class DemoRequest(BaseModel):
    code: str
    language: str

@app.post("/demo-review")
def demo_review(req: DemoRequest, request: Request):
    cleanup_demo_rate_limit()
    ip = request.client.host
    now = time.time()
    recent = [t for t in DEMO_RATE_LIMIT.get(ip, []) if now - t < DEMO_WINDOW_SECONDS]
    if len(recent) >= DEMO_MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Demo limit reached for now — sign up free to keep going!")
    recent.append(now)
    DEMO_RATE_LIMIT[ip] = recent

    if len(req.code) > DEMO_MAX_CODE_LENGTH:
        raise HTTPException(status_code=400, detail=f"Demo is limited to {DEMO_MAX_CODE_LENGTH} characters — sign up free for full reviews!")

    prompt = f"""You are an expert code reviewer. Analyze this {req.language} code and respond with ONLY valid JSON (no markdown fences) in exactly this structure:

{{
  "score": <integer 0-100>,
  "summary": "<2-3 sentence overview>",
  "good_parts": ["<thing done well>"],
  "bugs": ["<bug found, if any>"],
  "improvements": ["<suggested improvement>"]
}}

Keep it brief — this is a free preview.

Code:
{req.code}"""
    return call_gemini_json(prompt)

# ══════════════════════════════════════════
#  EMAIL OTP  (/send-otp, /verify-otp)
# ══════════════════════════════════════════

otp_store = {}
MAX_OTP_ATTEMPTS = 5

def cleanup_otp_store():
    """Removes OTP records that have already expired and were never verified.
    Without this, anyone who requests an OTP and abandons the signup (very
    common) leaves a permanent entry sitting in memory."""
    now = datetime.utcnow()
    expired_emails = [email for email, rec in otp_store.items() if now > rec["expires_at"]]
    for email in expired_emails:
        del otp_store[email]

RESEND_API_KEY = os.getenv("RESEND_API_KEY")
# Resend's testing sender only delivers to your verified account email.
# For public sign-ups, verify a domain in Resend and set RESEND_FROM_EMAIL.
RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "CodePulse AI <onboarding@resend.dev>")

class OTPRequest(BaseModel):
    email: EmailStr
    name: str = ""  # frontend no longer collects a name — falls back to the email's local part below

class OTPVerify(BaseModel):
    email: EmailStr
    otp: str

@app.post("/send-otp")
def send_otp(req: OTPRequest):
    display_name = req.name.strip() or req.email.split("@")[0]
    # One unified flow now: every email gets an OTP, whether it's a brand
    # new signup or a returning user logging back in. /verify-otp below
    # figures out which case it is and does the right thing.
    cleanup_otp_store()
    otp = str(random.randint(1000, 9999))
    otp_store[req.email] = {
        "otp": otp,
        "expires_at": datetime.utcnow() + timedelta(minutes=5),
        "name": display_name,
        "attempts": 0,
    }
    if not RESEND_API_KEY:
        otp_store.pop(req.email, None)
        raise HTTPException(status_code=500, detail="Email service is not configured")

    safe_name = html.escape(display_name)
    email_html = f"""
        <div style="font-family:Inter,sans-serif;background:#07070f;padding:40px;border-radius:16px;max-width:480px;margin:0 auto">
          <h2 style="color:#a78bfa;text-align:center">⚡ CodePulse AI</h2>
          <p style="color:#e2e0f0">Hey {safe_name}! 👋 Your verification code is:</p>
          <div style="background:rgba(139,92,246,0.15);border:1px solid rgba(139,92,246,0.3);
                      border-radius:12px;padding:24px;text-align:center;margin:20px 0">
            <div style="font-family:monospace;font-size:40px;font-weight:900;color:#a78bfa;letter-spacing:12px">{otp}</div>
          </div>
          <p style="color:#6b7280;font-size:12px;text-align:center">
            ⏰ Expires in 5 minutes · 🔒 Never share this code
          </p>
        </div>"""
    payload = json.dumps({
        "from": RESEND_FROM_EMAIL,
        "to": [str(req.email)],
        "subject": "🔐 Your CodePulse AI Verification Code",
        "html": email_html,
    }).encode("utf-8")
    request = URLRequest(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Content-Type": "application/json",
            "User-Agent": "codepulse-ai/1.0",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=20) as response:
            if response.status not in (200, 201, 202):
                raise RuntimeError(f"Email provider returned status {response.status}")
    except HTTPError as e:
        otp_store.pop(req.email, None)
        # Never expose provider credentials or detailed infrastructure errors.
        print(f"[resend] HTTP error {e.code}: {e.read().decode('utf-8', errors='replace')}")
        raise HTTPException(status_code=502, detail="Could not send verification email. Check sender and recipient configuration.")
    except (URLError, TimeoutError, RuntimeError) as e:
        otp_store.pop(req.email, None)
        print(f"[resend] delivery failed: {e}")
        raise HTTPException(status_code=502, detail="Email service temporarily unavailable. Please try again.")
    return {"message": "OTP sent"}

@app.post("/verify-otp")
def verify_otp(req: OTPVerify):
    cleanup_otp_store()
    record = otp_store.get(req.email)
    if not record:
        return {"verified": False}

    if datetime.utcnow() > record["expires_at"]:
        del otp_store[req.email]
        return {"verified": False, "reason": "expired"}

    if record["attempts"] >= MAX_OTP_ATTEMPTS:
        del otp_store[req.email]
        return {"verified": False, "reason": "locked"}

    if req.otp != record["otp"]:
        record["attempts"] += 1
        return {"verified": False, "reason": "wrong"}

    name = record["name"]
    del otp_store[req.email]

    # OTP confirmed — get the existing account if this email already has
    # one (returning user), or create it on the spot if not (new signup).
    # Either way we mint a custom token so the frontend can sign in with
    # signInWithCustomToken(), no password ever involved.
    try:
        try:
            user = firebase_auth.get_user_by_email(req.email)
        except firebase_auth.UserNotFoundError:
            user = firebase_auth.create_user(email=req.email, display_name=name)
        custom_token = firebase_auth.create_custom_token(user.uid)
        return {"verified": True, "token": custom_token.decode("utf-8")}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not sign in: {str(e)}")

# ── Health check ──
@app.get("/")
def root():
    return {"status": "CodePulse AI backend is running ✅"}