#!/usr/bin/env python3
"""
FaviconPro MCP Server — Favicon generator from image/text for AI agents.

Zero API keys. Pure Python stdlib. Freemium: 50 free calls, $7/mo unlimited.

Built for AgentPay Labs — one new product every day.
"""

import sys
import json
import base64
import html
import urllib.parse

# ── Rate limiting ───────────────────────────────────────────────────────────
FREE_LIMIT = 50
PRO_KEYS = {"PROL_AGENTPAY_DEMO": "demo"}
STRIPE_LINK = "https://buy.stripe.com/test_4gY5v62sXe7Z4aE000"  # placeholder

PRO_KEY = None
for i, arg in enumerate(sys.argv):
    if arg == "--pro-key" and i + 1 < len(sys.argv):
        PRO_KEY = sys.argv[i + 1]
IS_PRO = PRO_KEY in PRO_KEYS
call_counter = 0

def check_rate_limit():
    if IS_PRO:
        return None
    global call_counter
    call_counter += 1
    if call_counter > FREE_LIMIT:
        return {
            "error": f"Free tier limit ({FREE_LIMIT} calls). Upgrade to Pro ($7/mo unlimited).",
            "isError": True,
            "next_steps": [
                f"Buy Pro: {STRIPE_LINK}",
                "Restart server to reset counter",
                "Use --pro-key PROL_AGENTPAY_DEMO for testing",
            ],
            "calls_used": call_counter,
            "limit": FREE_LIMIT,
        }

# ── MCP Server (stdio) ───────────────────────────────────────────────────────
def log(msg):
    sys.stderr.write(f"{msg}\n")
    sys.stderr.flush()

def handle_initialize(id_):
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "faviconpro", "version": "0.1.0"},
        },
    }

def handle_tools_list(id_):
    return {
        "jsonrpc": "2.0",
        "id": id_,
        "result": {
            "tools": [
                {
                    "name": "favicon_from_text",
                    "description": "Generate favicon HTML tags and manifest.json from text.",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string", "description": "Text to use for favicon (e.g., site initials)"},
                            "bg_color": {"type": "string", "description": "Background color (hex)", "default": "#000000"},
                            "fg_color": {"type": "string", "description": "Foreground color (hex)", "default": "#FFFFFF"},
                        },
                        "required": ["text"],
                    },
                },
                {
                    "name": "favicon_from_image",
                    "description": "Generate favicon HTML tags and manifest.json from base64 image (placeholder).",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "image_base64": {"type": "string", "description": "Base64 encoded PNG/JPEG image"},
                            "size": {"type": "integer", "description": "Output size in pixels", "default": 32},
                        },
                        "required": ["image_base64"],
                    },
                },
            ],
        },
    }

def handle_tools_call(id_, name, arguments):
    # Rate limit check
    ratelimit = check_rate_limit()
    if ratelimit is not None:
        return {
            "jsonrpc": "2.0",
            "id": id_,
            "error": {"code": -32000, "message": json.dumps(ratelimit)},
        }

    if name == "favicon_from_text":
        text = arguments.get("text", "").strip()
        if not text:
            return {
                "jsonrpc": "2.0",
                "id": id_,
                "error": {"code": -32602, "message": "Text must not be empty"},
            }
        bg = arguments.get("bg_color", "#000000")
        fg = arguments.get("fg_color", "#FFFFFF")
        # Basic validation of hex colors
        if not (bg.startswith("#") and len(bg) == 7):
            bg = "#000000"
        if not (fg.startswith("#") and len(fg) == 7):
            fg = "#FFFFFF"
        # Generate SVG data URI
        svg_content = f'<svg xmlns="http://www.w3.org/2000/svg"><rect width="100%" height="100%" fill="{bg}"/><text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="{fg}" font-size="0.8em">{html.escape(text[:2])}</text></svg>'
        svg_encoded = urllib.parse.quote(svg_content)
        html_tags = f'<link rel="icon" href="data:image/svg+xml,{svg_encoded}">'
        manifest = {
            "name": "FaviconPro Generated",
            "icons": [
                {
                    "src": f"data:image/svg+xml,{svg_encoded}",
                    "sizes": "192x192",
                    "type": "image/svg+xml",
                }
            ],
            "theme_color": bg,
            "background_color": bg,
            "display": "standalone",
        }
        return {
            "jsonrpc": "2.0",
            "id": id_,
            "result": {
                "html_tags": html_tags,
                "manifest": manifest,
                "note": "SVG-based favicon; actual PNG generation would require PIL.",
            },
        }
    elif name == "favicon_from_image":
        img_b64 = arguments.get("image_base64", "")
        size = arguments.get("size", 32)
        if not img_b64:
            return {
                "jsonrpc": "2.0",
                "id": id_,
                "error": {"code": -32602, "message": "image_base64 required"},
            }
        html_tags = f'<link rel="icon" href="data:image/png;base64,{img_b64}" sizes="{size}x{size}">'
        manifest = {
            "icons": [
                {
                    "src": f"data:image/png;base64,{img_b64}",
                    "sizes": f"{size}x{size}",
                    "type": "image/png",
                }
            ]
        }
        return {
            "jsonrpc": "2.0",
            "id": id_,
            "result": {
                "html_tags": html_tags,
                "manifest": manifest,
                "note": "Image processing placeholder; actual resizing would require PIL.",
            },
        }
    else:
        return {
            "jsonrpc": "2.0",
            "id": id_,
            "error": {"code": -32601, "message": f"Tool not found: {name}"},
        }

def main():
    log("FaviconPro MCP Server starting (stdio mode)")
    while True:
        line = sys.stdin.readline()
        if not line:
            break
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg_id = request.get("id")
        method = request.get("method")
        if method == "initialize":
            response = handle_initialize(msg_id)
        elif method == "tools/list":
            response = handle_tools_list(msg_id)
        elif method == "tools/call":
            params = request.get("params", {})
            name = params.get("name")
            arguments = params.get("arguments", {})
            response = handle_tools_call(msg_id, name, arguments)
        else:
            response = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32603, "message": f"Method not found: {method}"},
            }
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()

if __name__ == "__main__":
    main()