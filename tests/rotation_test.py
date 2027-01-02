"""Historical replay only. No live adoption, publishing, or remote writes."""
import json, os, subprocess, tempfile
from pathlib import Path
from unittest.mock import patch
import rotation_anchor as a
import source_gate as g
import promotion



def dynamic(case, head, commit):
    """Real Git objects, simulated GitHub transport. No extra full builds."""
    g.git('reset','--hard',head)
    parent=a.PRODUCT
    real_run=subprocess.run
    for minor, fixed in ((4,g.JOINT_ROTATION),(5,a.SEED)):
        version='5.0.'+str(minor)
        if minor==4:
            # Model a separately reviewed engineering release, never publish it.
            Path('VERSION').write_text(version+'\n')
            with Path('README.md').open('a') as f:f.write('\nLocal engineering fixture\n')
            commit()
        old=g.git('rev-parse','HEAD')
        manifest=json.dumps(dict(source=old,version=version)).encode()
        def obj(*args,data=b''):
            return subprocess.check_output(['git','-c','user.name=fixture','-c',
                'user.email=test@example.org',*args],input=data).decode().strip()
        blob=obj('hash-object','-w','--stdin',data=manifest)
        tree=obj('mktree',data=f'100644 blob {blob}\tmanifest.json\n'.encode())
        product=obj('commit-tree',tree,'-p',parent,'-m','local product fixture')
        receipt=dict(schema=1,source=old,product=product,prior_stable=parent,tree=tree,
                     version=version,manifest_sha256=a.digest(manifest),
                     catalog_sha256='a'*64,package_sha256='b'*64)
        g.git('checkout',fixed,'--',*sorted(g.DUAL_PATHS))
        Path('VERSION').write_text('5.0.'+str(minor+1)+'\n')
        rotated=commit()
        refs={ref:product for ref in ('refs/heads/stable','refs/tags/v'+version,
              'refs/heads/candidate-'+version,'refs/heads/verified-'+version)}
        def transport(cmd,*args,**kwargs):
            if cmd[0]!='gh':return real_run(cmd,*args,**kwargs)
            if cmd[1:3]==['release','download']:
                case.assertEqual(cmd[3],'v'+version)
                (Path(cmd[cmd.index('--dir')+1])/'receipt.json').write_text(
                    json.dumps(payload,sort_keys=True,indent=2)+'\n')
                return
            case.assertEqual(cmd[1:3],['attestation','verify'])
            case.assertEqual(cmd[4:],['--signer-workflow',a.REPO+'/.github/workflows/release.yml',
                '--source-ref','refs/heads/main','--source-digest',old,'--repo',a.REPO])
            name=Path(cmd[3]).name
            seen.append(name)
            if name==reject:raise subprocess.CalledProcessError(1,cmd)
        def denied():
            result=g.baseline(product)
            case.assertIn('dualSourceProofError',result)
            case.assertNotIn('dualSourceProof',result)
        with patch.object(promotion,'refs',return_value=refs),patch.object(subprocess,'run',side_effect=transport):
            payload=receipt;reject=None;seen=[]
            with patch.object(promotion,'refs',return_value={}):denied()
            proof=g.baseline(product)
            case.assertEqual(proof['changedFamilies'],['bulk'],proof)
            case.assertEqual(proof['dualSourceProof']['otherCompat'],86)
            case.assertEqual(seen,['receipt.json','manifest.json'])
            for reject in ('manifest.json','receipt.json'):denied()
            reject=None
            for key in ('source','tree','product','prior_stable','manifest_sha256'):
                payload=dict(receipt);payload[key]='0'*len(receipt[key]);denied()
            payload=receipt
            with Path('README.md').open('a') as f:f.write('unpublished engineering change\n')
            commit();denied()
            g.git('reset','--hard',rotated)
            print('SIMULATED signed anchor rotation',version,'passed; unpublished, signature, receipt and tree negatives rejected')
        parent=product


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
            dynamic(case,head,commit)
        finally:
            if 'pin' in locals():pin.stop()
            os.chdir(start)
            g.git('worktree','remove','--force',str(root))
