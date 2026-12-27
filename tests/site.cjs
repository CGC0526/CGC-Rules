// Exercise actual site code offline with a minimal DOM, no remote scripts.
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync('web/index.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const fields={};
function el(){return {children:[],value:'',append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},setAttribute(){}}}
for(const [,id] of html.matchAll(/id="([^"]+)"/g))fields[id]=el();
const regions={};
for(const key of ['mainland-regional','overseas-regional']){
 regions[key]=fs.readFileSync('dist/sources/region-fallback/'+key+'.list','utf8').trim().split(/\r?\n/);
}
const ctx={regions,document:{getElementById:id=>fields[id],createElement:el},assert,
 data:JSON.parse(fs.readFileSync('dist/manifest.json')),rules:JSON.parse(fs.readFileSync('dist/provenance.json'))};
new vm.Script(script);
vm.runInNewContext(script.slice(0,script.lastIndexOf('init().catch'))+`
m=validate(JSON.stringify(data));ref='a'.repeat(40);paths=Object.entries(m.files);
for(const r of rules)(rows[r.owner]??=[]).push(r);
let copied;copy=x=>copied=x;
for(client of clients){
 for(const k of ['youtube','telegram','mainland-regional']){
  picked.clear();picked.add(k);batch();$('bf').onclick();
  const f=m.files[copied.slice((root+ref+'/').length)];assert.equal((f.aliasOf?m.files[f.aliasOf]:f).format,m.services[k].recommended[client]);
 }
 for(const pack of ['download-cn-selected','download-vendor-selected']){
  picked.clear();picked.add(pack);picked.add('apple-update');batch();assert.ok($('bf').disabled);
  picked.clear();picked.add('apple-update');picked.add(pack);batch();assert.ok(!$('bf').disabled);
 }
}
picked.clear();picked.add('google');picked.add('translate');$('probe').value='translate.google.com';
for(client of clients){
 batch();assert.ok($('trace').textContent.includes('首次命中 '+pretty('google')));
 assert.match($('warn').textContent,/遮蔽/);
 $('bf').onclick();assert.equal(copied.split('\\n').length,2);
 assert.ok(copied.split('\\n').every(x=>x.startsWith(root+ref+'/'+client+'/')&&m.files[x.slice((root+ref+'/').length)]));
 $('bs').onclick();assert.ok(copied.startsWith(root+'stable/'));
}
$('queue').children[1].children[1].onclick();
assert.ok($('trace').textContent.includes('首次命中 '+pretty('translate')));
$('probe').value='notgoogle.com';batch();assert.match($('trace').textContent,/未命中/);
for(const [net,yes,no] of [['10.0.0.0/8','10.255.255.255','11.0.0.0'],['2001:db8::/32','2001:db8::1','2001:db9::']]){
 const r={type:'IP-CIDR',value:net};
 assert.ok(matches(r,yes,ip(yes)));assert.ok(!matches(r,no,ip(no)));
}
picked.clear();picked.add('ads-hagezi-light');$('probe').value='telemetry.001-studio.com';batch();assert.match($('trace').textContent,/尚未验证/);
bulkSets.set('ads-hagezi-light',new Set(['telemetry.001-studio.com']));batch();assert.ok($('trace').textContent.includes('首次命中 '+pretty('ads-hagezi-light')));
$('probe').value='sub.telemetry.001-studio.com';batch();assert.match($('trace').textContent,/未命中/);
picked.clear();picked.add('sukka-reject-ip');$('probe').value='192.0.2.1';batch();assert.match($('warn').textContent,/ASN/);assert.match($('trace').textContent,/无法确定/);
for (const k of ['mainland-fallback','overseas-fallback']) assert.ok(!m.services[k]);
for (const k of ['mainland-regional','overseas-regional']) assert.ok(regionalIndex(regions[k]).total>0 || regions[k].length>0);
const region='mainland-regional';
const index=regionalIndex(['DOMAIN,login.example.org','DOMAIN-SUFFIX,media.example.org']);
assert.ok(index.has('login.example.org')&&!index.has('sub.login.example.org'));
assert.ok(index.has('media.example.org')&&index.has('img.media.example.org')&&!index.has('badmedia.example.org'));
assert.throws(()=>regionalIndex(['DOMAIN-KEYWORD,foo']));
const d=domainDelta(regionalIndex(['DOMAIN,login.example.org','DOMAIN-SUFFIX,example.org','DOMAIN-SUFFIX,other.net','DOMAIN,cdn.media.example.org']),index);
assert.equal(d.covered,2);assert.equal(d.partial,1);assert.equal(d.absent,1);
assert.equal(domainDelta(regionalIndex(['DOMAIN-SUFFIX,login.example.org']),index).partial,1);
picked.clear();picked.add(region);picked.add('translate');$('probe').value='translate.google.com';batch();
assert.match($('trace').textContent,/前置规则未完整验证/);
bulkSets.set(region,index);$('probe').value='img.media.example.org';batch();
assert.ok($('trace').textContent.includes('首次命中 '+pretty(region)));
$('compareCN').onclick();assert.match($('scopeResult').textContent,/完整覆盖 2/);
picked.clear();picked.add('overseas-regional');picked.add('apple-cn-cdn');batch();
assert.match($('warn').textContent,/移到地区规则之前/);
assert.ok($('bf').disabled);
picked.clear();picked.add('apple-cn-cdn');picked.add('overseas-regional');batch();
assert.ok(!$('bf').disabled);
picked.clear();
const cid='compat-geox-netflix-rules',cp='Surge/combined/'+cid+'.list';
info[cid]={parents:[],aliases:m.services[cid].aliases};
client='Surge';
const bcard=card(cp,m.files[cp]);
assert.ok(JSON.stringify(bcard).includes('Surge/short/combined/netflix.list'));
assert.ok(!JSON.stringify(bcard).includes('NSZA156'));
assert.equal(m.files[m.shortPaths[cp]].aliasOf,cp);
for(const c of ['Surge','Loon','Stash','Shadowrocket','mihomo']){
 const matched=Object.entries(m.shortPaths).filter(([p,q])=>p.startsWith(c+'/')&&m.services[m.files[p].id].shortStem.endsWith('-domains')&&q.includes('/short/'));
 assert.ok(matched.length>0,c);
 for(const [p,q] of matched){assert.ok(!/-domains\.[^.]+$/.test(q),q);assert.equal(m.files[q].aliasOf,p)}
}
bcard.children[2].children[0].onclick();assert.equal(copied,root+'stable/'+m.shortPaths[cp]);
if(m.retiredPaths){
 const [old,mapping]=Object.entries(m.retiredPaths)[0];
 assert.equal(Object.values(m.retiredPaths).filter(r=>r.kind!=='regional-supplement').length,278);
 assert.equal(Object.values(m.retiredPaths).filter(r=>r.kind==='regional-supplement').length,22);
 assert.equal(retiredLookup(root+'stable/'+old).target,root+'stable/'+mapping.replacement);
 assert.equal(retiredLookup(old).target,root+'stable/'+mapping.replacement);
 assert.equal(retiredLookup(root+ref+'/'+old),null);
 assert.equal(retiredLookup('https://other.example/stable/'+old),null);
 $('q').value=root+'stable/'+old;showMigration();assert.equal($('migration').hidden,false);
 $('migration').children[2].onclick();assert.equal(copied,root+'stable/'+mapping.replacement);
 fallback=true;assert.equal(retiredLookup(old).target,root+ref+'/'+mapping.replacement);fallback=false;
}

fallback=true;batch();assert.ok($('bs').disabled);
`,ctx);
console.log('five clients, order, suffix boundary, IP and fallback passed');
;(async()=>{
 const crypto=require('node:crypto'),raw=fs.readFileSync('dist/manifest.json','utf8'),prov=fs.readFileSync('dist/provenance.json','utf8');
 const H=x=>crypto.createHash('sha256').update(x).digest('hex');
 const saved={raw,prov,ref:'b'.repeat(40),h:H(raw)},meta={ref:'c'.repeat(40),hash:H(raw),aiMirror:true};
 const testCtx={...ctx,raw,prov,saved,meta,H,scenario:'offline',calls:[],console};
 const source=script.slice(0,script.lastIndexOf('init().catch'))+`
 hash=async x=>H(x);saveSnapshot=async()=>{};
 readSnapshot=async()=>{calls.push('cache');return scenario==='bad-cache'?{...saved,h:'f'.repeat(64)}:saved};
 get=async url=>{
  calls.push(url);
  if(url==='./release.json'&&scenario!=='offline')return JSON.stringify(meta);
  if(url==='./fallback.json')return raw;
  if(url==='./provenance.json')return prov;
  throw Error('simulated network unavailable')
 };
 (async()=>{
  const offline=await loadVerifiedSnapshot();
  assert.ok(offline.fallback);assert.equal(offline.snapshot.ref,saved.ref);assert.ok(calls.includes('cache'));
  scenario='bad-cache';calls.length=0;
  const bundle=await loadVerifiedSnapshot();
  assert.ok(bundle.fallback);assert.equal(bundle.snapshot.ref,meta.ref);
  scenario='skew';calls.length=0;
  const both=await loadVerifiedSnapshot();assert.equal(both.snapshot.ref,meta.ref);
 })()
 `;
 await vm.runInNewContext(source,testCtx);
 console.log('offline release metadata failure, corrupt cache, and verified bundle fallback passed');
 // Keep the exact-overlay tests in the existing Verify entry point.
 require('node:child_process').execFileSync(process.execPath,['web/test-overlay.cjs','dist'],{stdio:'inherit'});
})().catch(e=>{console.error(e);process.exitCode=1});
