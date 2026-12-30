"""Package observed regression and environment evidence for figure 17."""
from pathlib import Path
from importlib.metadata import version
import platform,json,subprocess,os
root=Path(__file__).parent
def log(k):
    b=(root/(k+'.log')).read_bytes()
    return b.decode('utf16' if b.startswith(b'\xff\xfe') else 'utf8')
qa=dict(pytest=log('regression').strip().splitlines()[-1],
        lint_warnings=log('lint').count(': warning '),lint_errors=log('lint').count(': error '),
        node=subprocess.check_output(['node','--version'],text=True).strip(),
        platform=platform.platform(),cpu_count=os.cpu_count(),python=platform.python_version(),
        packages={k:version(k) for k in ['torch','torch-geometric','numpy','ortools','matplotlib','simpy','pytest']})
if (root/'browser.log').exists():
    qa['browser']=[x for x in log('browser').splitlines() if x.startswith('PASS')]
if (root/'build.log').exists():
    qa['build']=[x for x in log('build').splitlines() if 'built in' in x]
(root/'qa.json').write_text(json.dumps(qa,indent=2),encoding='utf8')
print(json.dumps(qa))

