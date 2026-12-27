const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const path=require('node:path');
const root=path.resolve(process.argv[2]||'dist')+'/';
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const js=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(x=>x[1]).find(x=>x.includes('function validate(raw)'));
const raw=fs.readFileSync(root+'manifest.json','utf8'),manifest=JSON.parse(raw);
let calls=[];
const elements=new Map();
const make=()=>({textContent:'',value:'',children:[],replaceChildren(...x){this.children=x},append(...x){this.children.push(...x)},setAttribute(){},classList:{add(){}}});
const element=k=>{if(!elements.has(k))elements.set(k,make());return elements.get(k)};
const c={console,crypto:crypto.webcrypto,TextEncoder,AbortSignal,fetch:async u=>{calls.push(u);if(u.startsWith('https:'))throw Error('test offline');return {ok:true,text:async()=>fs.readFileSync(root+u.replace(/^\.\//,''),'utf8')}},document:{getElementById:element,createElement:make},raw,assert};
vm.createContext(c);
// Omit the asynchronous browser initialization; invoke the actual validation and matching functions.
vm.runInContext(js.replace(/init\(\)\.catch\([^\n]*\)\s*$/,'')+'\n m=validate(raw);ref=JSON.parse(raw).source;paths=Object.entries(m.files).filter(([p,d])=>d.client);',c);
const p=vm.runInContext(`
(async()=>{
 const k='cn-business-direct', path='overrides/e18-direct-exact.list';
 const expected=['support-cn.samsung.com.cn','www.acer.com.cn','www.ikea.cn','consumer.panasonic.cn'];
 await loadBulk(k,m.services[k],{ref});
 assert.ok(bulkSets.has(k));const v=bulkSets.get(k);
 assert.equal(v.exact.size,4);
 for(const h of expected){
  assert.ok(v.has(h));assert.ok(!v.has('sub.'+h));assert.ok(!v.has(h.split('.').slice(1).join('.')));
 }
 info[k]={parents:[],aliases:[]};
 for(const cli of clients){
  const matches=paths.filter(([p,d])=>d.id===k&&d.client===cli&&d.format===recommended(k,cli));
  assert.equal(matches.length,1);client=cli;
  const [p,d]=matches[0],box=card(p,d);
  assert.ok(JSON.stringify(box).includes('已批准策略意图：DIRECT'));
  for(const h of expected)assert.ok(JSON.stringify(box).includes('DOMAIN,'+h+',DIRECT'));
 }
 for(const [field,value] of [['scope','regional-fallback'],['type','DOMAIN-SUFFIX'],['policy','PROXY'],['matchesPath','sources/bulk/hagezi-light.txt'],['sha256','0'.repeat(64)]]){
  const bad=JSON.parse(raw);bad.services[k].bulk[field]=value;
  assert.throws(()=>validate(JSON.stringify(bad)),/invalid policy overlay metadata/);
 }
 const extra=JSON.parse(raw);extra.services.youtube.bulk=extra.services[k].bulk;
 assert.throws(()=>validate(JSON.stringify(extra)),/invalid policy overlay metadata/);
 copy=x=>{};client='Surge';
 for(const other of ['global-reviewed-expanded','mainland-regional','overseas-regional']){
  picked.clear();picked.add(other);picked.add(k);batch();
  assert.equal($('bf').disabled,true);assert.equal($('bs').disabled,true);
  picked.clear();picked.add(k);picked.add(other);batch();
  assert.equal($('bf').disabled,false);assert.equal($('bs').disabled,false);
 }
 const original=get,originalHash=m.files[path].sha256;
 const rows=expected.map(h=>'DOMAIN,'+h);
 const fixtures=[['wrong digest',rows.join('\\n')+'\\n',true],['suffix',['DOMAIN-SUFFIX,'+expected[0],...rows.slice(1)].join('\\n')+'\\n',false],['duplicate',[rows[0],rows[0],...rows.slice(2)].join('\\n')+'\\n',false]];
 for(const [name,body,corruptHash] of fixtures){
  const digest=corruptHash?'0'.repeat(64):await hash(body);
  m.files[path].sha256=digest;m.services[k].bulk.sha256=digest;
  get=async()=>body;bulkSets.delete(k);bulkFailed.delete(k);
  await loadBulk(k,m.services[k],{ref});assert.ok(bulkFailed.has(k),name);assert.ok(!bulkSets.has(k),name);
 }
 m.files[path].sha256=originalHash;m.services[k].bulk.sha256=originalHash;get=original;
 return [Object.keys(m.services).length,expected.length];
})()`,c);
p.then(x=>console.log('Site JS manifest validation, exact overlay boundaries, metadata/digest/duplicate rejection, card and order passed',x[0],x[1])).catch(e=>{console.error(e);process.exitCode=1});
