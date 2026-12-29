# online-exam-monitoring-platform
An AI-powered online exam monitoring and integrity analytics platform.

## Candidate API authentication

Set a private `SECRET_KEY` of at least 32 characters in the project-root
`.env` file before starting the backend. Generate one with
`python -c "import secrets; print(secrets.token_urlsafe(32))"` and keep it
out of source control.

Candidate login returns a bearer token. Exam-session operations and candidate
photo capture require that token, and candidates can only manage their own
sessions. In Swagger, use **Authorize** and enter the token returned by login.

Admins can review the latest 100 monitoring events for a session from the
`/admin` page after signing in. The event-review API requires an admin token.

The candidate event API allows an event type to be recorded once per session
every 5 seconds. A repeated event within that cooldown receives HTTP 429 and a
`Retry-After` header. Admin report timestamps are displayed in Indian Standard
Time (IST); stored event timestamps remain UTC.

## Webcam face-presence monitoring

During an `IN_PROGRESS` exam, the candidate dashboard requests camera access
and checks for a face in the browser. A `FACE_MISSING` event is recorded after
8 seconds without a detected face; `CAMERA_UNAVAILABLE` is recorded if camera
access fails or the camera disconnects. Candidates cannot pause or resume
sessions. Monitoring stops when the exam is submitted.

Video frames are processed locally and are not uploaded. The browser sends
face-detection sample counts in batches to `/sessions/{session_id}/face-metrics`;
the backend stores them in SQLite and exposes the calculated face-presence ratio
in the admin session report. This ratio is based on successful detector checks,
not continuous video time, and browser-reported metrics are not tamper-proof.
Only monitoring event types and sample counts are sent to the backend. The
face-detection model is served from the frontend, while MediaPipe's WebAssembly
runtime is loaded from jsDelivr, so initialization requires an internet
connection. Camera access requires localhost or HTTPS and candidate permission.

## Module 3.1: Integrity analysis and session reports

Admins can load `/sessions/{session_id}/report` from the admin dashboard to
review the session status, event counts, integrity indicator, and complete
event timeline. Reports can be downloaded as CSV or JSON. The endpoint requires
an admin token.

The Pandas scoring service starts at 100 and subtracts 10 per `TAB_HIDDEN`, 5
per `WINDOW_BLUR`, and 15 per `FACE_MISSING` event, with a floor of 0.
`CAMERA_UNAVAILABLE` is counted and displayed but does not lower the indicator
because it may represent a technical problem. When face samples are available,
the score also subtracts up to 20 points based on the face-presence ratio; no
face samples means no face-presence penalty. Scores from 81-100 are labelled
Low risk, 61-80 Medium risk, and 0-60 High risk. A score of 60 or lower
automatically marks an active or paused session `DISQUALIFIED` and ends it.
These weights and thresholds are defined in
`app/services/integrity_analysis.py`. The score is a rule-based indicator, not
proof of misconduct.

## Module 3.2: Platform analytics

Admins can load `/admin/analytics` from the admin dashboard. It summarizes
started sessions with key totals, a 14-day session-start trend, status counts,
integrity-indicator score ranges, monitoring-event totals, and the ten most
recent sessions. Recent-session links open the report lookup with the session
ID prefilled. The event-frequency heatmap compares average event counts across
the score-derived Low, Medium, and High tiers. Since these tiers are based on
the same event and face-presence signals, the heatmap is descriptive rather
than independent evidence.

The K-means view groups sessions by standardized monitoring-event counts and
face-presence ratios, then summarizes each group for exploration. It forms up
to three groups and uses the median observed face-presence ratio when a session
has no face samples (or 0.5 when all ratios are missing). Group numbers are
arbitrary, are not risk labels, and must not be used by themselves to infer
misconduct.
Integrity indicators are rule-based decision-support signals for human review,
not proof of misconduct. Analytics are returned as compact JSON; charts are
rendered by the frontend without generating image files.

## Ollama AI integrity reports

Admins can generate an advisory report for a started session by entering its
session ID. The backend derives event counts, score penalties, integrity score,
risk label, and sampled face-presence metrics from stored monitoring records.
Only this minimized summary is sent to Ollama; candidate name, email, session
ID, images, and event timestamps are excluded. Session reports require a local
Ollama endpoint (`localhost`, `127.0.0.1`, or `::1`) and an installed local
model. Set `OLLAMA_BASE_URL` and `OLLAMA_MODEL` only to local Ollama settings
for this workflow. If no model is configured, an installed local model is
selected automatically. Install one, for example, with
`ollama pull llama3.2:3b`.

The synthetic Low, Medium, and High scenarios remain available for demos.
Synthetic profiles may use an Ollama Cloud model if explicitly configured;
real session reports reject cloud models and non-loopback endpoints. Reports
are schema-validated and advisory only, not proof of misconduct or automated
disciplinary decisions.

## Module 3.3: High-risk alerts and screenshot evidence

When a session reaches High risk (integrity score 60 or lower), the backend
disqualifies the active exam and creates one alert for that session. The
candidate browser then captures one JPEG webcam frame and uploads it using the
candidate's session token. If capture or upload fails, the candidate sees an
error and the alert is still recorded without evidence. Admins can review and
update alert status in the dashboard and view available evidence through the
authenticated API.

Evidence is encrypted before it is stored in SQLite and is deleted after two
days. Expired evidence is cleaned up at startup, hourly, and when alert/evidence
lists are accessed. Configure `EVIDENCE_ENCRYPTION_KEY` in the ignored
project-root `.env` file with a Fernet key; generate one locally with
`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.
Keep the key backed up and private: evidence encrypted with a lost key cannot
be recovered. Screenshots are captured only for high-risk/disqualified
sessions, not continuously, and are never sent to an AI model.

## Deploying on Render

The root `render.yaml` Blueprint defines a FastAPI API service and a React
static site on the `main` branch. Connect the repository to Render and
create a Blueprint from that branch. The frontend is configured to call
`https://examguard-api-e7ek.onrender.com`, and the API allows the frontend at
`https://examguard-web-a5dz.onrender.com`. Update `VITE_API_BASE_URL` and
`CORS_ORIGINS` in the Blueprint if the Render service domains change.

Render generates `SECRET_KEY`. When prompted for `EVIDENCE_ENCRYPTION_KEY`,
provide a Fernet key generated locally with
`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.
Set `ADMIN_PASSWORD` in Render to a private password of at least 16 characters;
the admin username is `admin`. The API creates or updates this admin account
when it starts. Never use `admin` as the password or commit secrets.

The Blueprint connects the API to a free Render Postgres database for session,
candidate, monitoring, and alert records. Free Render Postgres is limited to
1 GB, has no backups, and expires after 30 days; upgrade it in Render for
longer-term use. Existing local SQLite data is not copied into Postgres.
Candidate registration photos remain on the API's ephemeral filesystem and
can be lost after a restart or redeploy. Hosted AI session reports are
unavailable unless Ollama is running locally alongside the API.

## AI fundamentals demo exam

The candidate exam page includes a five-question multiple-choice demo about AI.
Candidates can select one option per question and submit the exam to see their
marks. The backend grades submitted choices using its answer key and stores the
marks with the session; individual answers are not stored. Marks are displayed
to the candidate after submission and in the admin session report. They are
demo-exam results, not independently verified evidence of exam performance.
