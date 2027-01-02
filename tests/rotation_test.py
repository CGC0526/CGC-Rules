"""Historical replay only. No live adoption, publishing, or remote writes."""
import json, os, subprocess, tempfile
from pathlib import Path
from unittest.mock import patch
import rotation_anchor as a
import source_gate as g
import promotion


def run(case):
    head=g.git('rev-parse','HEAD')
    g.ensure_commit(a.CONTROL)
    for obj in (a.SEED,a.PRODUCT,g.JOINT_ROTATION):
        g.ensure_commit(obj)
    start=os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'work'
        g.git('worktree','add','--quiet','--detach',str(root),a.CONTROL)
        try:
            os.chdir(root)
            def commit():
                g.git('add','-A')
                g.git('-c','user.name=test','-c','user.email=test@example.org','commit','-qm','fixture')
                return g.git('rev-parse','HEAD')
            g.git('checkout',g.JOINT_ROTATION,'--',*sorted(g.DUAL_PATHS))
            replay=commit()
            case.assertNotEqual(a.graph(head,g.DUAL_PATHS),a.graph(a.CONTROL,g.DUAL_PATHS))
            refs={k:a.PRODUCT for k in ('refs/heads/stable','refs/tags/v5.0.3',
                   'refs/heads/verified-5.0.3','refs/heads/candidate-5.0.3')}
            # Replay historical references even after later releases.
            pin=patch.object(promotion,'refs',return_value=refs)
            pin.start()
            proof=g.baseline(a.PRODUCT)
            case.assertEqual(proof['changedFamilies'],['bulk'],proof)
            case.assertEqual(proof['dualSourceProof']['otherCompat'],86)
            print('Historical structural replay only:',replay)

            for key in ('refs/heads/stable','refs/tags/v5.0.3','refs/heads/verified-5.0.3','refs/heads/candidate-5.0.3'):
                with patch.object(promotion,'refs',return_value={**refs,key:'0'*40}):
                    case.assertIn('dualSourceProofError',g.baseline(a.PRODUCT))
                    print('rejected',key)
            lock=json.loads(Path(g.BULK_LOCK).read_bytes())
            del lock['authority']
            Path(g.BULK_LOCK).write_text(json.dumps(lock))
            commit()
            invalid=g.baseline(a.PRODUCT)
            case.assertIn('dualSourceProofError',invalid)
            case.assertNotIn('dualSourceProof',invalid)
            print('rejected removed authority')
            g.git('reset','--hard',replay)
            for path in ('docs/v503-receipt.json','build/compile.py','build/new_consumer.py',
                         'overrides/protect.txt','sources/compat/geox-primary.json',
                         'sources/network-lock.json','.github/workflows/check.yml','VERSION'):
                with Path(path).open('ab') as f:f.write(b'negative fixture\n')
                commit()
                case.assertIn('dualSourceProofError',g.baseline(a.PRODUCT))
                print('rejected',path)
                g.git('reset','--hard',replay)
            g.git('update-index','--chmod=+x',g.BULK_DATA)
            g.git('-c','user.name=test','-c','user.email=test@example.org','commit','-qm','mode')
            g.git('reset','--hard','HEAD')
            case.assertFalse(g.dual_tree(a.SEED,g.git('rev-parse','HEAD'),a.PRODUCT,g.DUAL_PATHS,False))
            print('rejected mode')
        finally:
            if 'pin' in locals():pin.stop()
            os.chdir(start)
            g.git('worktree','remove','--force',str(root))
