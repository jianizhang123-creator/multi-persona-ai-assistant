#!/usr/bin/env python3
"""
Multi-Persona AI Assistant Demo - Web Version
Start: python3 app.py
Open:  http://localhost:8080
"""

import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs

import anthropic

PROMPTS_DIR = Path(__file__).parent / "prompts"
HTML_PATH = Path(__file__).parent / "index.html"
MODEL = "claude-sonnet-4-20250514"


def load_prompt(filename):
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8")


SAFETY_LAYER = load_prompt("SAFETY_LAYER.md")
PERSONA_LAYERS = {
    "warm": load_prompt("PERSONA_WARM.md"),
    "sarcastic": load_prompt("PERSONA_SARCASTIC.md"),
    "humorous": load_prompt("PERSONA_HUMOROUS.md"),
}
SCENARIO_RULES = load_prompt("SCENARIO_RULES.md")
QUOTE_RULES = load_prompt("QUOTE_RULES.md")


def build_system_prompt(persona_id, route_type):
    prompt = SAFETY_LAYER + "\n\n"
    prompt += PERSONA_LAYERS[persona_id] + "\n\n"
    prompt += SCENARIO_RULES if route_type == "scenario" else QUOTE_RULES
    return prompt


def call_llm(persona_id, route_type, query, r_result, scenario=None, scenario_value=None, profile=""):
    system_prompt = build_system_prompt(persona_id, route_type)

    if route_type == "scenario":
        user_prompt = f"""根据以下用户信息，以你的人设风格回复用户————

记录信息：{query}

以下是这位用户的行为变量:
{scenario}: {scenario_value}

以下是对应的分析结果:
{json.dumps(r_result, ensure_ascii=False, indent=2)}
"""
    else:
        user_prompt = f"""根据以下用户信息，以你的人设风格回复用户————

记录信息：{query}

以下是对应的分析结果：
{json.dumps(r_result, ensure_ascii=False, indent=2)}

用户已经记录了: 30 天
"""
        if profile:
            user_prompt += f"\n以下是这位用户的画像供参考:\n{profile}\n"

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        max_tokens=200,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = response.content[0].text.strip()
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    return json.loads(text)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PATH.read_bytes())
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/api/reply":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))

            persona = body.get("persona", "warm")
            query = body.get("query", "")
            scenario = body.get("scenario")
            scenario_value = body.get("scenario_value")
            frequency = body.get("frequency", "occasional")

            # Routing logic
            if frequency == "never":
                result = {"quote": None, "route": "skipped"}
            elif scenario:
                r_result = body.get("r_result", {"type": "accounting"})
                try:
                    result = call_llm(persona, "scenario", query, r_result, scenario, scenario_value)
                    result["route"] = "scenario"
                except Exception as e:
                    result = {"quote": None, "error": str(e)}
            elif frequency == "always":
                r_result = body.get("r_result", {"type": "accounting"})
                profile = body.get("profile", "")
                try:
                    result = call_llm(persona, "quote", query, r_result, profile=profile)
                    result["route"] = "quote"
                except Exception as e:
                    result = {"quote": None, "error": str(e)}
            else:
                result = {"quote": None, "route": "skipped"}

            result["persona"] = persona
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(result, ensure_ascii=False).encode())

        elif self.path == "/api/batch":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            results = {}
            for pid in ["warm", "sarcastic", "humorous"]:
                body_copy = {**body, "persona": pid}
                try:
                    scenario = body_copy.get("scenario")
                    frequency = body_copy.get("frequency", "occasional")
                    query = body_copy.get("query", "")
                    r_result = body_copy.get("r_result", {"type": "accounting"})

                    if frequency == "never":
                        results[pid] = {"quote": None, "route": "skipped"}
                    elif scenario:
                        res = call_llm(pid, "scenario", query, r_result, scenario, body_copy.get("scenario_value"))
                        res["route"] = "scenario"
                        results[pid] = res
                    elif frequency == "always":
                        res = call_llm(pid, "quote", query, r_result, profile=body_copy.get("profile", ""))
                        res["route"] = "quote"
                        results[pid] = res
                    else:
                        results[pid] = {"quote": None, "route": "skipped"}
                except Exception as e:
                    results[pid] = {"quote": None, "error": str(e)}

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(results, ensure_ascii=False).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        print(f"  {args[0]}")


if __name__ == "__main__":
    port = 8080
    server = HTTPServer(("127.0.0.1", port), Handler)
    print(f"""
╔══════════════════════════════════════════╗
║   Multi-Persona AI Demo Started          ║
║   Open: http://localhost:{port}            ║
║   Press Ctrl+C to stop                   ║
╚══════════════════════════════════════════╝
""")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()
