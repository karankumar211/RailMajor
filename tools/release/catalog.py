"""Generate a route and ORM inventory without opening application storage."""
import os, secrets, json, sys
from pathlib import Path
sys.path.insert(0, os.getcwd())
os.environ.update(DATABASE_URL='sqlite:///:memory:',JWT_SECRET=secrets.token_hex(48),ENVIRONMENT='testing')
from console16.gateway import app,core
from app.database.db import Base
routes=[]
for name,a in [('gateway',app),('core',core)]:
    for r in a.routes:
        if not hasattr(r,'endpoint'):continue
        methods=','.join(sorted(getattr(r,'methods',[]) or ['WS']))
        routes.append([name,methods,r.path,r.endpoint.__module__+'.'+r.endpoint.__name__])
    for path,item in a.openapi()['paths'].items():
        for method,op in item.items():
            if not any(n==name and p==path and method.upper() in m for n,m,p,_ in routes):
                routes.append([name,method.upper(),path,op.get('summary','')])
schema=[[t.name,', '.join(c.name for c in t.columns),', '.join(sorted(f.target_fullname for f in t.foreign_keys))] for t in Base.metadata.tables.values()]
Path('../docs/catalog.json').write_text(json.dumps(dict(routes=routes,schema=schema),indent=2),encoding='utf8')
print(len(routes),len(schema))
