import sys,subprocess,json,tempfile
from pathlib import Path as P
sys.path.insert(0,'build')
from verify import verify
fixed='e2d7c0ff05f378b4ba15060b03072479fab1cfb6'
with tempfile.TemporaryDirectory() as d:
    subprocess.run(['git','clone','--quiet','--depth=1','-b','candidate-1.0.0','https://github.com/CGC0526/CGC-Rules.git',d],check=True)
    if subprocess.check_output(['git','-C',d,'rev-parse','HEAD'],text=True).strip()!=fixed:raise ValueError('candidate moved')
    if json.loads(P(d,'manifest.json').read_text())['files']!=json.loads(P('dist/manifest.json').read_text())['files']:raise ValueError('rebuild mismatch')
    verify(sys.argv[1] if len(sys.argv)>1 else fixed,d)
