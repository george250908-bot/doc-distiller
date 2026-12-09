from __future__ import annotations
import argparse, json, re, sys, urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "DocDistiller/0.1 (+https://example.invalid)"})
    with urllib.request.urlopen(req, timeout=30) as r: return r.read()


def discover(url: str):
    """Prioritize llms.txt, then OpenAPI, then linked documentation pages."""
    candidates = [url]
    base = url.rstrip("/")
    if not url.endswith("llms.txt"): candidates.insert(0, base + "/llms.txt")
    if not url.endswith("openapi.json"): candidates += [base + "/openapi.json", base + "/openapi.yaml", base + "/swagger.json"]
    for candidate in candidates:
        try:
            body = get(candidate)
            txt = body.decode("utf-8", "replace")
            if candidate.endswith("llms.txt") or txt.lstrip().startswith("#") and "http" in txt:
                links = re.findall(r"\[[^]]+\]\((https?://[^)]+)\)", txt)
                for link in links:
                    try:
                        spec = json.loads(get(link))
                        if "openapi" in spec or "swagger" in spec: return spec, link, "llms.txt -> OpenAPI"
                    except Exception: continue
                continue
            try: spec = json.loads(body)
            except Exception: continue
            if isinstance(spec, dict) and ("openapi" in spec or "swagger" in spec): return spec, candidate, "OpenAPI"
            if candidate == url:
                # Preserve HTML index as a fallback and inspect referenced JSON/YAML specs.
                refs = re.findall(r'(?:href=["\'])([^"\']+\.(?:json|yaml|yml))(?:["\'])', txt, re.I)
                for ref in refs:
                    try:
                        spec_url=urljoin(url,ref); spec=json.loads(get(spec_url))
                        if "openapi" in spec or "swagger" in spec: return spec,spec_url,"documentation index -> OpenAPI"
                    except Exception: pass
        except Exception: continue
    raise ValueError("No readable llms.txt or JSON OpenAPI spec found; YAML requires PyYAML, HTML-only docs need a supported link to machine-readable schema.")


def operations(spec):
    global_sec=spec.get("security", [])
    schemes=spec.get("components",{}).get("securitySchemes",spec.get("securityDefinitions",{}))
    def resolve_ref(obj):
        ref=obj.get("$ref") if isinstance(obj,dict) else None
        if not ref or not ref.startswith("#/" ): return obj
        cur=spec
        try:
            for part in ref[2:].split("/"): cur=cur[part.replace("~1","/").replace("~0","~")]
            return cur
        except (KeyError,TypeError): return obj
    out=[]
    for path,item in spec.get("paths",{}).items():
      common=item.get("parameters",[])
      for method,op in item.items():
        if method.lower() not in {"get","post","put","patch","delete","head","options"} or not isinstance(op,dict): continue
        params=list(common)+list(op.get("parameters",[])); pars=[]
        for p in params:
            p=resolve_ref(p)
            if "$ref" in p: continue
            sch=p.get("schema",p); pars.append({"name":p.get("name","param"),"in":p.get("in","query"),"required":p.get("required",False),"type":sch.get("type","Any"),"description":p.get("description","")})
        # OpenAPI 3 request body is represented as a single optional typed payload.
        rb=op.get("requestBody",{}); content=rb.get("content",{}); body_schema=next(iter(content.values()),{}).get("schema",{}) if content else {}
        if rb: pars.append({"name":"body","in":"body","required":rb.get("required",False),"type":body_schema.get("type","dict"),"description":"JSON request body"})
        security=op.get("security",global_sec); auth="none"
        if security:
            names=sorted({name for requirement in security for name in requirement})
            auth=", ".join(f"{n} ({schemes.get(n,{}).get('type','security scheme')})" for n in names) or "security required"
        out.append({"method":method.upper(),"path":path,"operationId":op.get("operationId",f"{method}_{path}"),"summary":op.get("summary",op.get("description","")),"parameters":pars,"auth":auth})
    return out


def pytype(t): return {"integer":"int","number":"float","boolean":"bool","array":"list","object":"dict","string":"str"}.get(t,"Any")
def identifier(s):
    s=re.sub(r"[^0-9a-zA-Z_]","_",s)
    if not s or s[0].isdigit(): s="api_"+s
    return s


def generate(spec, source, mode, outdir):
    outdir=Path(outdir); outdir.mkdir(parents=True,exist_ok=True); ops=operations(spec)
    server=spec.get("servers",[{}])[0].get("url") if spec.get("servers") else spec.get("host")
    if spec.get("swagger") and server: server=spec.get("schemes",["https"])[0]+"://"+server+spec.get("basePath","")
    if not server: server=source.split("/",3)[:3]; server="/".join(server)
    server=server.rstrip("/")
    (outdir/"interfaces.json").write_text(json.dumps({"source":source,"discovery":mode,"base_url":server,"interfaces":ops},indent=2,ensure_ascii=False)+"\n")
    lines=['"""Generated by DocDistiller. Review before production use."""','from typing import Any','import json, urllib.request, urllib.error','',f'BASE_URL = {server!r}','', 'class APIClient:', '    def __init__(self, base_url: str = BASE_URL, token: str | None = None, timeout: float = 20.0):', '        self.base_url, self.token, self.timeout = base_url.rstrip("/"), token, timeout','']
    for i,o in enumerate(ops):
        args=[]
        for p in o['parameters']:
            nm=identifier(p['name']); typ=pytype(p['type']); default='' if p['required'] else ' = None'; args.append(f'{nm}: {typ}{default}')
        signature=', '.join(['self']+args)
        lines += [f'    def {identifier(o["operationId"])}({signature}) -> Any:',f'        """{o["method"]} {o["path"]} — {o["summary"][:180]}"""','        path = '+repr(o['path'])]
        for p in o['parameters']:
            nm=identifier(p['name'])
            if p['in']=='path': lines.append(f'        path = path.replace("{{{p["name"]}}}", urllib.parse.quote(str({nm}), safe=""))')
        lines += ['        query = {}','        payload = None']
        for p in o['parameters']:
            nm=identifier(p['name'])
            if p['in']=='query': lines.append(f'        if {nm} is not None: query[{p["name"]!r}] = {nm}')
            if p['in']=='body': lines.append(f'        payload = {nm}')
        lines += [f'        return self._request({o["method"]!r}, path, query, payload)','']
    lines += ['    def _request(self, method: str, path: str, query: dict, payload: Any) -> Any:', '        import urllib.parse','        url = self.base_url + path','        if query: url += "?" + urllib.parse.urlencode(query, doseq=True)','        headers = {"Accept": "application/json", "User-Agent": "DocDistiller/0.1"}','        if self.token: headers["Authorization"] = "Bearer " + self.token','        data = json.dumps(payload).encode() if payload is not None else None','        if data is not None: headers["Content-Type"] = "application/json"','        req = urllib.request.Request(url, data=data, headers=headers, method=method)','        with urllib.request.urlopen(req, timeout=self.timeout) as response:','            raw = response.read()','            return json.loads(raw) if raw else None','']
    (outdir/"client.py").write_text('\n'.join(lines))
    tests=outdir/"smoke_tests"; tests.mkdir(exist_ok=True)
    for i,o in enumerate(ops):
        call_args=[]
        for p in o['parameters']:
            if p['in']=='path': call_args.append(f'{identifier(p["name"])}={"\"octocat\"" if p["name"]=="username" else "\"openai\"" if p["name"]=="owner" else "\"openai-python\"" if p["name"]=="repo" else "\""+p["name"]+"\""}')
            elif p['required'] and p['in']=='query': call_args.append(f'{identifier(p["name"])}=0')
        func=identifier(o['operationId']); (tests/f"test_{i:03d}_{func}.py").write_text(f'''"""Generated smoke test; explicitly opt in before network access."""\nimport os, sys, importlib.util\n_pkg = os.path.dirname(os.path.dirname(__file__))\n_spec = importlib.util.spec_from_file_location("docdistiller_client_{i}", os.path.join(_pkg, "client.py"))\n_module = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_module)\nAPIClient = _module.APIClient\n\ndef test_smoke():\n    if os.getenv("DOC_DISTILLER_RUN_SMOKE") != "1":\n        import pytest; pytest.skip("Set DOC_DISTILLER_RUN_SMOKE=1 to make live requests")\n    result = APIClient(token=os.getenv("API_TOKEN")).{identifier(func)}({", ".join(call_args)})\n    assert result is not None\n''')
    readme=f'''# API package\n\nGenerated from [{source}]({source}) via {mode}. Total operations parsed: **{len(ops)}**.\n\n## Authentication\n\nSee `interfaces.json` for the operation-level declared security scheme. Provide `API_TOKEN`/`token` where applicable. Generated smoke tests are opt-in to avoid unintended network calls.\n\n## Files\n\n- `interfaces.json`: methods, paths, parameters, authentication metadata.\n- `client.py`: typed Python client methods.\n- `smoke_tests/`: one opt-in pytest file per parsed operation.\n\nRun: `DOC_DISTILLER_RUN_SMOKE=1 pytest smoke_tests/ -q`. Generated test invocation arguments are heuristics; inspect required business-specific inputs before running.\n'''
    (outdir/"README.md").write_text(readme)
    return ops


def main():
    ap=argparse.ArgumentParser(prog="doc-distiller",description="Distill public API documentation into a typed client and smoke tests")
    ap.add_argument("url",help="Documentation index, llms.txt or OpenAPI JSON URL")
    ap.add_argument("-o","--output",default="distilled-api")
    ap.add_argument("--spec-file",help="Local OpenAPI JSON override")
    a=ap.parse_args()
    try:
        if a.spec_file: spec=json.loads(Path(a.spec_file).read_text()); source=a.url; mode="local OpenAPI JSON"
        else: spec,source,mode=discover(a.url)
        ops=generate(spec,source,mode,a.output); print(f"Generated {len(ops)} operations in {a.output} (source: {source})")
    except Exception as e: print(f"doc-distiller: {e}",file=sys.stderr); return 2
    return 0
if __name__=="__main__": raise SystemExit(main())
