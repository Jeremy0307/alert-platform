import argparse
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "api"

parser = argparse.ArgumentParser(description="Generate API documentation")
parser.add_argument("--url", default="http://127.0.0.1:8000")
args = parser.parse_args()

with urlopen(args.url.rstrip("/") + "/openapi.json", timeout=15) as response:
    spec = json.load(response)

DOCS.mkdir(parents=True, exist_ok=True)

(DOCS / "openapi.json").write_text(
    json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

lines = [
    "# AlertPlatform - Endpoints API",
    "",
    f"Version : {spec['info']['version']}",
    "",
    "Documentation generated from the FastAPI OpenAPI specification.",
    "",
]

count = 0

for path, operations in spec["paths"].items():
    for method, operation in operations.items():
        if method not in {"get", "post", "put", "patch", "delete", "head", "options", "trace"}:
            continue

        count += 1
        security = operation.get("security", spec.get("security", []))
        schemes = sorted({name for item in security for name in item})

        lines.extend([
            f"## {method.upper()} `{path}`",
            "",
            f"**Operation :** {operation.get('summary', '')}",
            "",
            "**Authentification :** " + (", ".join(schemes) or "No Bearer authentication declared"),
            "",
        ])

        if operation.get("description"):
            lines.extend([operation["description"], ""])

        for parameter in operation.get("parameters", []):
            lines.append(f"- Parameter `{parameter['name']}` ({parameter['in']})")

        schema = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})

        if schema:
            lines.append(f"- JSON body : `{schema.get('$ref', 'inline schema')}`")

        lines.extend([
            "",
            "**HTTP responses :** " + ", ".join(operation.get("responses", {})),
            "",
        ])

lines.extend([
    "## Notes",
    "",
    "Additional business errors may be returned even when not explicitly declared in OpenAPI.",
    "",
])

(DOCS / "ENDPOINTS.md").write_text("\n".join(lines), encoding="utf-8")

print(f"Documentation generated: {count} operations.")
