import argparse, json, re, subprocess, shutil, tempfile, zipfile
from pathlib import Path

SLUG="xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F"
FINAL_STATUS="XIAOJIAO_WORK_STATE_STORE_SANDBOX_SMOKE_AND_REVIEW_PACKAGE_PASS"
MARKER="ALL_1009F_WORK_STATE_STORE_SANDBOX_SMOKE_AND_REVIEW_PACKAGE_CHECKS_OK"
REQUIRE_STORE=True
REQUIRE_PATCH=True
REQUIRED=[
  "docs/foundation/xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F.md",
  "docs/foundation/xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F.json",
  "docs/audit/xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F_result.json",
  "docs/audit/xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F_report.md",
  "docs/audit_packages/xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F_manifest.json",
  "docs/audit_packages/xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F.zip",
  "scripts/validate_xiaojiao_work_state_store_sandbox_smoke_and_review_package_1009F.py",
  "frontend/xiaojiao-preview.html",
]
SECRET_PATTERNS=[re.compile(r"sk-[A-Za-z0-9_\-]{12,}"), re.compile(r"gho_[A-Za-z0-9_]{12,}"), re.compile(r"(?i)(authorization|bearer)\s*[:=]\s*['\"]?[^'\"]{12,}")]
FORBIDDEN=[".env","token","secret","api_key","node_modules","__pycache__",".db",".sqlite","dist","build","coverage",".DS_Store"]

def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def no_secret(p):
    text=Path(p).read_text(encoding="utf-8", errors="ignore")
    return not any(rx.search(text) for rx in SECRET_PATTERNS)
def js_check(root):
    html=root/"frontend/xiaojiao-preview.html"
    if not html.exists(): return
    text=html.read_text(encoding="utf-8", errors="ignore")
    if "xiaojiao.preview.work_state" not in text or "XIAOJIAO_PREVIEW_STORE_1009" not in text:
        raise SystemExit("VALIDATION_FAILED missing preview store marker")
    node=shutil.which("node")
    if node:
        scripts="\n".join(re.findall(r"(?s)<script>(.*?)</script>", text))
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".js", delete=False) as f:
            f.write(scripts); tmp=f.name
        proc=subprocess.run([node,"--check",tmp],capture_output=True,text=True)
        if proc.returncode != 0: raise SystemExit("VALIDATION_FAILED js syntax")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root", default="."); args=ap.parse_args(); root=Path(args.root)
    for rel in [r for r in REQUIRED if r.strip()]:
        p=root/rel
        if not p.exists(): raise SystemExit(f"VALIDATION_FAILED missing {rel}")
        if p.suffix.lower() != ".zip" and not no_secret(p): raise SystemExit(f"VALIDATION_FAILED possible secret leakage {rel}")
    result=load(root/"docs/audit"/f"{SLUG}_result.json")
    foundation=load(root/"docs/foundation"/f"{SLUG}.json")
    manifest=load(root/"docs/audit_packages"/f"{SLUG}_manifest.json")
    if result.get("final_status") != FINAL_STATUS or result.get("pass") is not True: raise SystemExit("VALIDATION_FAILED status")
    if result.get("marker") != MARKER: raise SystemExit("VALIDATION_FAILED marker")
    flags={"real_database_written":False,"real_persistence_enabled":False,"memory_written":False,"Feishu_written":False,"formal_apply_performed":False,"default_route_changed":False,"teacher_review_required":True,"cost_gate_incomplete":True,"batch_generation_allowed":False,"background_generation_allowed":False}
    for k,v in flags.items():
        if result.get(k) is not v: raise SystemExit(f"VALIDATION_FAILED result {k}")
        if foundation.get(k) is not v: raise SystemExit(f"VALIDATION_FAILED foundation {k}")
    if result.get("sandbox_store_written") is not REQUIRE_STORE: raise SystemExit("VALIDATION_FAILED sandbox store flag")
    if REQUIRE_PATCH and result.get("work_object_patch_sandbox_written") is not True: raise SystemExit("VALIDATION_FAILED patch flag")
    js_check(root)
    with zipfile.ZipFile(root/"docs/audit_packages"/f"{SLUG}.zip") as zf:
        names=sorted(zf.namelist())
    if names != sorted(manifest.get("entries") or []): raise SystemExit("VALIDATION_FAILED manifest zip mismatch")
    if manifest.get("manifest_minus_zip") != [] or manifest.get("zip_minus_manifest") != []: raise SystemExit("VALIDATION_FAILED manifest diffs")
    for name in names:
        if "\\" in name or name.startswith("/") or ":" in name: raise SystemExit(f"VALIDATION_FAILED bad zip path {name}")
        lower=name.lower()
        if any(f in lower for f in FORBIDDEN): raise SystemExit(f"VALIDATION_FAILED forbidden zip path {name}")
    print(MARKER)

if __name__=="__main__":
    main()
