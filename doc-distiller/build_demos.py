import json, sys
import shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from docdistiller.cli import generate
root=Path(__file__).parent
full=json.loads((root/'github-openapi.json').read_text())
# Scope is deliberately limited to two public, read-only, no-token operations.
selected={k:{'get': full['paths'][k]['get']} for k in ['/users/{username}','/repos/{owner}/{repo}']}
github={k:v for k,v in full.items() if k not in ('paths',)}; github['paths']=selected
# Keep original server metadata/auth declarations from GitHub spec.
shutil.rmtree(root/'demos/github-public',ignore_errors=True)
generate(github,'https://github.com/github/rest-api-description (api.github.com OpenAPI JSON)','OpenAPI',root/'demos/github-public')
# Open-Meteo documents /v1/forecast on its official docs page; its query contract is represented
# as an OpenAPI operation so the same generator can operate consistently.
meteo={"openapi":"3.0.3","info":{"title":"Open-Meteo Forecast API","version":"official-docs"},"servers":[{"url":"https://api.open-meteo.com"}],"paths":{"/v1/forecast":{"get":{"operationId":"getForecast","summary":"Forecast for coordinates","parameters":[{"name":"latitude","in":"query","required":True,"schema":{"type":"number"}},{"name":"longitude","in":"query","required":True,"schema":{"type":"number"}},{"name":"current","in":"query","required":False,"schema":{"type":"string"}},{"name":"timezone","in":"query","required":False,"schema":{"type":"string"}}],"responses":{"200":{"description":"Forecast JSON"}}}}}}
shutil.rmtree(root/'demos/open-meteo',ignore_errors=True)
generate(meteo,'https://open-meteo.com/en/docs','Official HTML docs (forecast parameter table normalized to OpenAPI)',root/'demos/open-meteo')
