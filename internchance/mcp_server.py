"""InternChance MCP server (official MCP Python SDK) for Claude Desktop, Claude Code, VS Code or Cursor:

    python mcp_server.py               # stdio
    python mcp_server.py --http        # Streamable HTTP on http://127.0.0.1:8000/mcp

Read-only and rule-based: no AI calls and nothing stored. Only profile_stats uses the internet."""

from __future__ import annotations

import argparse
import secrets
from datetime import date
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from . import APP_NAME, APP_VERSION, CHECKED, REPO_URL, checks, content, lookups, model, practice
from . import resume as rs
from .web import ISSUES

LIVE = ToolAnnotations(readOnlyHint=True, openWorldHint=True)
LOCAL = ToolAnnotations(readOnlyHint=True, openWorldHint=False, idempotentHint=True)
Stream = Literal["tech", "core", "science", "bio", "commerce", "management", "design", "law", "arts", "other"]
Role = Literal["software", "web", "data", "ml", "mobile", "cloud", "security", "uiux", "marketing", "business", "finance", "hr", "mechanical", "bio", "legal", "content"]
NOTE = content.NOT_A_GUARANTEE[0] + " " + content.WHY_NOT[0]
INSTRUCTIONS = ("InternChance helps students in India prepare for internships. Always show the note that comes with a score: it is only a calculation, not a guarantee. "
                "Never tell a student they will or will not be selected. Real internships never charge a fee: point people who already paid to 1930 and cybercrime.gov.in. "
                "If a student sounds in distress, give Tele-MANAS 14416 and 112 (India).")


def build_server(log_level: str = "INFO") -> MCPServer:
    server = MCPServer(APP_NAME, title="InternChance by Ibtidaa Tech", instructions=INSTRUCTIONS, website_url=REPO_URL, version=APP_VERSION, log_level=log_level)

    @server.tool(annotations=LOCAL)
    def readiness_score(cgpa: Annotated[float, Field(ge=0, le=10)], stream: Stream = "tech", dsa_solved: Annotated[int | None, Field(ge=0)] = None, skill_level: Annotated[int | None, Field(ge=1, le=5)] = None,
                        projects: Annotated[int | None, Field(ge=0)] = None, events: Annotated[int | None, Field(ge=0)] = None, certs: Annotated[int | None, Field(ge=0)] = None,
                        internships: Annotated[int | None, Field(ge=0)] = None, communication: Annotated[int | None, Field(ge=1, le=5)] = None) -> dict:
        """Calculated internship shortlist chance with what moved it and the next steps that help most. Use dsa_solved for tech, skill_level (1-5) for other streams."""
        raw = {"cgpa": cgpa, "dsa_solved": dsa_solved if stream == "tech" else None, "level": skill_level, "projects": projects, "events": events, "certs": certs, "internships": internships, "communication": communication}
        s = model.score(raw)
        return {"chance_percent": s.chance, "stage": content.BANDS[s.band][0], "moved_by": s.parts, "next_steps": [x | {"tip": content.STEP_TIPS[x["name"]][0]} for x in s.steps], "note": NOTE}

    @server.tool(annotations=LOCAL)
    def ats_check(resume_text: Annotated[str, Field(min_length=80, max_length=40000)], job_description: Annotated[str, Field(max_length=12000)] = "") -> dict:
        """ATS-style resume check (0-100) with problems to fix and, with a job description, matching and missing skills."""
        a = rs.ats(resume_text, job_description)
        a["issues"] = [ISSUES[k][0].format(d=v) for k, v in a["issues"]]
        return a | {"note": "An ATS-style check. Real company software differs, and a high score does not guarantee selection."}

    @server.tool(annotations=LOCAL)
    def offer_check(message: Annotated[str, Field(min_length=20, max_length=8000)]) -> dict:
        """Warning signs of a fake internship offer in a message, email or advert."""
        r = checks.check_offer(message)
        return {"level": r["level"], "verdict": checks.OFFER_LEVEL[r["level"]][0], "reasons": [{"why": checks.FLAG_TEXT[f["key"]][0], "found": f["quote"]} for f in r["flags"]], "what_to_do": [x[0] for x in checks.OFFER_NEXT],
                "note": "Finding no signs does not prove an offer is genuine."}

    @server.tool(annotations=LOCAL)
    def skill_roadmap(role: Role, skills: list[str], weeks: Annotated[int, Field(ge=2, le=16)] = 8, hours_per_week: Annotated[int, Field(ge=2, le=40)] = 8) -> dict:
        """Skill gap for a role and a week-by-week plan with free courses."""
        r = checks.roadmap(role, skills, weeks, hours_per_week)
        return {k: r[k] for k in ("match", "found", "missing", "plan")} | {"courses": [{"name": n, "url": u} for n, u in r["courses"]]}

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
    def practice_questions(section: Literal["aptitude", "dsa", "cs"] = "aptitude", count: Annotated[int, Field(ge=1, le=10)] = 5, lang: Literal["en", "hi", "ur"] = "en") -> list[dict]:
        """Practice questions with options, answer and explanation."""
        out = [practice.question(i, lang) for i in practice.pick(section, count, secrets.token_hex(4))]
        return [{"question": q["q"], "options": q["opts"], "answer": q["opts"][q["ans"]], "why": q["exp"]} for q in out]

    @server.tool(annotations=LOCAL)
    def programmes() -> dict:
        """Internship and open-source programmes for students in India, with dates and official links."""
        today = date.today()
        return {"checked": CHECKED, "note": "Dates change. Confirm on the official page.", "programmes": [
            {"name": p["name"], "for": p["for"][0], "opens": str(p["open"] or ""), "closes": str(p["close"] or ""), "days_left": (p["close"] - today).days if p["close"] else None,
             "usual_time": p.get("window", ("",))[0], "status": content.STATUS[p["status"]][0], "url": p["url"]} for p in content.PROGRAMS]}

    @server.tool(annotations=LOCAL)
    def pm_internship_check(age: Annotated[int, Field(ge=10, le=80)], study: Literal["none", "distance", "final", "full", "school"] = "none", full_time_job: bool = False, premier_institute_graduate: bool = False,
                            professional_degree: bool = False, other_government_scheme: bool = False, family_income_above_12_lakh: bool = False, government_employee_family: bool = False) -> dict:
        """Quick check against the published PM Internship Scheme rules (guidelines of 12 March 2026)."""
        r = checks.pmis(age, study, full_time_job, premier_institute_graduate, professional_degree, other_government_scheme, family_income_above_12_lakh, government_employee_family)
        return {"seems_eligible": r["ok"], "reasons_against": [x[0] for x in r["no"]], "also_needed": [x[0] for x in r["ask"]], "benefits": [x[0] for x in content.PMIS["facts"]], "status": content.PMIS["status"][0],
                "portal": content.PMIS["url"], "helpline": content.PMIS["helpline"], "note": "Only the official portal decides."}

    @server.tool(annotations=LIVE)
    def profile_stats(github: str = "", codeforces: str = "") -> dict:
        """Public profile facts: GitHub checklist and Codeforces solved count. Give one or more user names."""
        out: dict = {}
        for key, name, fn in (("github", github, lookups.github), ("codeforces", codeforces, lookups.codeforces)):
            if name.strip():
                try:
                    out[key] = fn(name)
                except lookups.LookupFailed as e:
                    out[key] = {"error": e.key}
        if not out:
            raise ToolError("Give at least one user name.")
        return out

    @server.resource("internchance://about", title="About InternChance", mime_type="text/markdown")
    def about() -> str:
        """What InternChance is and how its score works."""
        return (f"# InternChance by Ibtidaa Tech\n\nFree internship help for students in English, Hindi and Urdu.\n\n**{content.NOT_A_GUARANTEE[0]}**\n\nThe base weights were learned from a synthetic dataset whose label follows "
                f"`{model.BASE['label_formula']}`. Other weights were chosen by the author.\n\nUN SDG 8 (decent work) and SDG 4 (education). Source code: {REPO_URL}")

    @server.prompt(title="Plan my next four weeks")
    def four_weeks(profile: str, role: str = "software") -> str:
        return (f"Use readiness_score and skill_roadmap for this student, then write a kind four-week plan with at most two tasks a week. Show the note that the score is only a calculation, not a guarantee.\n\nRole: {role}\nProfile: {profile}")

    return server


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="InternChance MCP server")
    parser.add_argument("--http", action="store_true", help="serve Streamable HTTP instead of stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    server = build_server()
    if args.http:
        print(f"InternChance MCP server on http://{args.host}:{args.port}/mcp  (Ctrl+C to stop)", flush=True)
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
