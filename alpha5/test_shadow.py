import json,os,tempfile,unittest
from pathlib import Path
from .shadow import run

class Shadow(unittest.TestCase):
    def test_short_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'trial'
            run(Path(os.environ['FIXED']),out)
            data=json.loads((out/'shadow.json').read_bytes())
            rows=data['changes']
            aliases={p:v for p,v in rows.items() if 'aliasOf' in v}
            self.assertEqual(len(aliases),9)
            for p,v in aliases.items():
                self.assertEqual(v['aliasOf'],p.replace('global-plus.','global-reviewed-expanded.'))
                self.assertEqual(v['after'],rows[v['aliasOf']]['after'])
