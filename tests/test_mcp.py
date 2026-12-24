import asyncio
import json

from mcp import Client
from test_core import RESUME

from internchance.mcp_server import build_server


def test_mcp_tools():
    async def go():
        async with Client(build_server(log_level="ERROR")) as c:
            names = {t.name for t in (await c.list_tools()).tools}

            async def call(name, **args):
                r = await c.call_tool(name, args)
                assert not r.is_error, (name, r.content)
                return r.content[0].text
            s = json.loads(await call("readiness_score", cgpa=8.4, dsa_solved=200, projects=3))
            assert "not a guarantee" in s["note"] and s["next_steps"][0]["tip"]
            assert "Docker" in await call("ats_check", resume_text=RESUME, job_description="Python, Docker")
            assert json.loads(await call("offer_check", message="Pay a refundable deposit of Rs 1500 today"))["level"] == "high"
            assert "plan" in await call("skill_roadmap", role="data", skills=["SQL"])
            assert "answer" in await call("practice_questions", section="dsa", count=2)
            assert "Summer of Code" in await call("programmes")
            assert json.loads(await call("pm_internship_check", age=30))["seems_eligible"] is False
            assert "offline" in await call("profile_stats", github="octocat")
            assert (await c.call_tool("profile_stats", {})).is_error
            assert [str(r.uri) for r in (await c.list_resources()).resources] == ["internchance://about"]
            return names
    assert len(asyncio.run(go())) == 8
