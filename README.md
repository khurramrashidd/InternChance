# InternChance

**Free internship preparation for students in India: a readiness score that explains itself, plus resume, interview, practice, planning and safety tools.**
A product of [Ibtidaa Tech](https://ibtidaatech.com) · *From Beginning to Impact*

**Live app:** https://internchance.onrender.com (free Render plan, so the first load after a quiet period can take about a minute)

Works in **English, Hindi and Urdu**, on phones and computers. Every tool works without an account.

> **The score is only a calculation, not a guarantee of selection or rejection.** The app says so next to every score, in the PDF,
> on the share picture, on shared and public pages, in the class CSV, in the API and in the MCP answers.

![Home](docs/screenshots/home.jpg)

## What the score is, honestly

The base model learns from `data/internship_data.csv`. That dataset is **synthetic**. Its label follows one formula with no exceptions in all
5,000 rows (a test checks this):

```
0.30*cgpa + 0.25*dsa + 0.20*projects + 0.15*hackathons + 0.10*certs > 5.0
```

So these results on 1,000 held-out rows show only how well a model copies that formula. They say **nothing** about real hiring.

| Model | Accuracy | F1 | ROC AUC | Brier |
|---|---|---|---|---|
| Always "not shortlisted" (baseline) | 0.844 | 0.000 | 0.500 | 0.156 |
| Random Forest (first version of this app) | 0.966 | 0.886 | 0.994 | 0.025 |
| Logistic regression (used now) | 0.870 | 0.286 | 0.992 | 0.073 |

- **Why logistic regression?** Every point it gives can be explained, and it needs no machine learning library on the server. It is strongly
  regularised on purpose, so it gives gradual answers instead of 0% or 100%.
- **A bug it fixes:** the old form asked for 0 to 500 DSA problems, but the model was trained on a 1 to 5 scale. Problems solved are now mapped
  to that scale (50, 150, 300 and 500 are the steps).
- **Other inputs** (past internships, portfolio, referral, college, communication, resume score, skill match) use weights **chosen by the
  author**, because no data exists for them. Leaving one empty never changes the score, and no college lowers it.
- **Other streams** use the same weights with different labels, so those scores are an even rougher guide.
- **Learning from real results:** signed-in users can report, with consent, whether they were shortlisted. After 200 reports (at least 30 of
  each result) the admin can retrain. The new weights start from the old ones and are used only if they do at least as well on held-out reports.

`python train_model.py` rebuilds `data/model.json` and the table above.

## Features

**Prepare**
- **Readiness score** for 10 streams: what moved it, the next steps that help most, what-if sliders, an anonymous peer comparison (after 50
  scores in a stream), an explanation from the coach, a PDF career report.
- **Resume check:** reads a PDF, fills in your score form, gives an ATS-style score, compares it with a job description, and shows what a
  recruiter sees in 6 seconds. **Line rewriter** and an ATS-friendly **resume builder** (PDF).
- **Mock interview:** typed or spoken answers, marks for structure, tips. **Speaking coach** (pace, filler words), **self-introduction**
  writer, HR and group discussion bank.
- **Daily practice** (aptitude, DSA, CS core) with a streak, unlimited extra questions and a **timed mock test**.
- **Skill roadmap** for 16 roles, week by week, with free courses and a YouTube learning hub.

**Show your work**
- **GitHub check**, **Codeforces** count (LeetCode has no public API, so that number is typed in), **good first issues**, **project ideas** with a README template, **LinkedIn** writer,
  an optional **public page** (18+ only) and a private, read-only **mentor link**.

**Apply safely**
- **Fake offer check**, cover letters, cold emails, **referral** and follow-up messages, **programmes and dates** with calendar export,
  **PM Internship Scheme** check, **offer comparison** after living costs, company brief, steps after a rejection.
- **Tracker:** applications board, weekly goals, practice log, deadlines, score history.

**Colleges:** a placement cell can score a class CSV. The file is processed in memory and never stored.

**Share:** WhatsApp, copy link, or a ready-made picture. The link holds only the score, stage and stream.

**Admin:** result reports, calibration and drift, retraining, feedback, hiding public pages.

**Removed from the first version:** "Find jobs". An AI invented those listings, so the companies and openings were not real.

## UN Sustainable Development Goals

| Goal | How InternChance serves it |
|---|---|
| **SDG 8: Decent Work and Economic Growth** (targets 8.5, 8.6) | Helps young people reach first jobs on fairer terms, and protects them from fee fraud and fake offers. |
| **SDG 4: Quality Education** (target 4.4) | Free skill plans, practice and feedback for work, in three languages. |

## Privacy and safety

- Resumes, chats, offer messages and class files are never stored. The resume and offer checks use rules, not AI.
- Coach and writing tools send your text to free AI services. The app says so and asks people to leave out ID and bank details.
- Without an account, saved work stays in the browser. With one, the app stores a name, a scrambled code (not the email), the tracker, any page
  you publish and the results you choose to report. Everything can be downloaded or deleted.
- The peer comparison stores only counts per stream.
- If a message suggests someone may harm themselves, the app shows **Tele-MANAS 14416** and **112** instead of an AI answer.
- Fraud help points to **1930** and cybercrime.gov.in.

## Free services

| Service | Used for | Key |
|---|---|---|
| Pollinations | Coach and writing (first try) | none |
| Cloudflare Workers AI, Groq, Google Gemini (up to 3 keys), OpenRouter free models | Fallbacks, in this order | optional |
| Built-in answers | Every AI tool still answers when all AI is down | none |
| GitHub API, Codeforces API | Public profile lookups | none (optional `GITHUB_TOKEN`) |
| Firebase Authentication and Firestore (shared `ibtidaasdg` project, under `apps/internchance/`) | Optional sign-in and saved data | service account |
| Render | Hosting | none |

## Facts and sources (checked on 23 December 2026)

- **PM Internship Scheme:** Ministry of Corporate Affairs guidelines of 12 March 2026, read through press reports: age 18 to 25, Rs 9,000 a month,
  Rs 6,000 one-time grant, 6 or 9 months, final-year students with an NOC. The pilot round was extended until December 2026 and nothing after it had
  been announced. The app sends people to pminternship.mca.gov.in for the final word.
- **Programme dates:** GSoC 2027 (Google's flyer), MLH Fellowship, LFX Mentorship (CNCF's planning page), JNCASR, IIT Bhubaneswar and the Science
  Academies. Dates marked "expected" are not announced. Update `PROGRAMS` in `internchance/content.py` each season.

## API and MCP

`/developers` lists the free JSON API (`/api/score`, `/api/ats`, `/api/offer-check`, `/api/programs`, `/api/practice`). The first version's
`/predict`, `/analyze` and `/chat` still answer with the same fields.

The MCP server gives Claude Desktop, Claude Code, VS Code or Cursor 8 tools: `readiness_score`, `ats_check`, `offer_check`, `skill_roadmap`,
`practice_questions`, `programmes`, `pm_internship_check`, `profile_stats`.

```
python mcp_server.py            # stdio (VS Code reads .vscode/mcp.json)
python mcp_server.py --http     # http://127.0.0.1:8000/mcp
```

```json
{"mcpServers": {"internchance": {"command": "C:\\path\\to\\InternChance\\.venv\\Scripts\\python.exe",
                                  "args": ["C:\\path\\to\\InternChance\\mcp_server.py"]}}}
```

## Run locally (Windows CMD)

```
cd InternChance
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
set INTERNCHANCE_DEV_LOGIN=1
python app.py
```

Open http://127.0.0.1:5000. `INTERNCHANCE_DEV_LOGIN=1` adds test sign-in buttons on your own computer; it is ignored on Render.

## Deploy on Render

The existing service needs no change: build `pip install -r requirements.txt`, start `gunicorn app:app`. Push to `main` and it redeploys.
Without Firebase the app uses SQLite, which Render's free plan wipes at every restart, and sign-in stays off.

To switch on sign-in and permanent data, run `python scripts\firebase_setup.py` and paste the lines of
`firebase-setup\render_env_internchance.txt` into Render → InternChance → Environment.

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY`, `GEMINI_API_KEY_2`, `GEMINI_API_KEY_3` | none | tried one after another, as in the first version |
| `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN`, `POLLINATIONS_API_KEY` | none | optional AI fallbacks |
| `OPENROUTER_MODEL` | `openrouter/free` | another model name can be set later |
| `FIREBASE_SERVICE_ACCOUNT`, `FIREBASE_WEB_CONFIG` | none | sign-in and Firestore |
| `INTERNCHANCE_ADMIN_EMAILS` | khurramrashid0786@gmail.com | comma-separated admin Google accounts |
| `GITHUB_TOKEN` | none | raises GitHub's lookup limit; no scopes needed |
| `INTERNCHANCE_AI_PER_HOUR` / `INTERNCHANCE_DATA_PER_HOUR` | 30 / 40 | limits per visitor |
| `INTERNCHANCE_CLOUD_TEXT_PER_DAY` | 600 | daily cap on keyed AI calls |
| `SECRET_KEY` | made and stored by the app | set it to keep share links and sign-ins valid without Firestore |

## Project structure

```
app.py                  start file for Render and local runs
train_model.py          rebuilds data/model.json from the synthetic dataset
mcp_server.py           MCP server launcher
internchance/
  model.py              the score, its explanation, retraining and drift
  resume.py             PDF reading, ATS-style check, 6-second view
  checks.py             offer check, PM scheme, roadmap, offers, calendar, class CSV
  practice.py           question generators and bank
  ai.py, llm.py         coach tasks with built-in answers, and the free AI chain
  lookups.py            GitHub, Codeforces
  services.py, store.py accounts, saved work, reports, public pages; Firestore or SQLite
  web.py                pages, tools and API
  pdf.py, content.py    PDFs and share picture; all texts in three languages
templates/, static/     pages and front end
tests/                  66 tests: model, resume, checks, AI fallbacks, every page and tool in 3 languages, accounts, MCP
```

## Licence and credits

© 2026 Ibtidaa Tech. All rights reserved. The code is here to read. To use, copy or change it, ask ibtidaatech@gmail.com
first. Parts made by others keep their own licences. See [LICENSE](LICENSE).

Built by [Khurram Rashid](https://www.linkedin.com/in/khurramrashidd) for Ibtidaa Tech. Fonts: Noto (SIL Open Font License).

© 2026 Ibtidaa Tech · [ibtidaatech.com](https://ibtidaatech.com) · ibtidaatech@gmail.com
