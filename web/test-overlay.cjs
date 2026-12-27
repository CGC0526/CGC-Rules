const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const path=require('node:path');
const root=path.resolve(process.argv[2]||'dist')+'/';
const html=fs.readFileSync(__dirname+'/index.html','utf8');
const js=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(x=>x[1]).find(x=>x.includes('function validate(raw)'));
const raw=fs.readFileSync(root+'manifest.json','utf8'),manifest=JSON.parse(raw);
let calls=[];
const elements=new Map();
const element=k=>{if(!elements.has(k))elements.set(k,{textContent:'',value:'',replaceChildren(){},append(){},setAttribute(){}});return elements.get(k)};
const c={console,crypto:crypto.webcrypto,TextEncoder,AbortSignal,fetch:async u=>{calls.push(u);if(u.startsWith('https:'))throw Error('test offline');return {ok:true,text:async()=>fs.readFileSync(root+u.replace(/^\.\//,''),'utf8')}},document:{getElementById:element,createElement:()=>element('new')},raw,assert};
vm.createContext(c);
// Omit the asynchronous browser initialization; invoke the actual validation and matching functions.
vm.runInContext(js.replace(/init\(\)\.catch\([^\n]*\)\s*$/,'')+'\n m=validate(raw);ref=JSON.parse(raw).source;paths=Object.entries(m.files).filter(([p,d])=>d.client);',c);
const p=vm.runInContext("(async()=>{const k='cn-business-direct';await loadBulk(k,m.services[k],{ref});assert.equal(bulkSets.has(k),true);const v=bulkSets.get(k);assert.equal(v.exact.size,4);for(const h of v.exact){assert.equal(v.has(h),true);assert.equal(v.has('sub.'+h),false);assert.equal(v.has(h.split('.').slice(1).join('.')),false)}for(const cli of clients){assert.equal(paths.filter(([p,d])=>d.id===k&&d.client===cli&&d.format===recommended(k,cli)).length,1)}return [Object.keys(m.services).length,[...v.exact]]})()",c);
p.then(x=>console.log('Site JS manifest validation and exact overlay boundaries passed',x[0],x[1].length)).catch(e=>{console.error(e);process.exitCode=1});
