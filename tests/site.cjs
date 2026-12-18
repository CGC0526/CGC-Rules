// Exercise actual site code offline with a minimal DOM, no remote scripts.
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync('web/index.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const fields={};
function el(){return {children:[],value:'',append(...x){this.children.push(...x)},replaceChildren(...x){this.children=x},setAttribute(){}}}
for(const [,id] of html.matchAll(/id="([^"]+)"/g))fields[id]=el();
const ctx={document:{getElementById:id=>fields[id],createElement:el},assert,
 data:JSON.parse(fs.readFileSync('dist/manifest.json')),rules:JSON.parse(fs.readFileSync('dist/provenance.json'))};
new vm.Script(script);
vm.runInNewContext(script.slice(0,script.lastIndexOf('init().catch'))+`
m=validate(JSON.stringify(data));ref='a'.repeat(40);paths=Object.entries(m.files);
for(const r of rules)(rows[r.owner]??=[]).push(r);
let copied;copy=x=>copied=x;
picked.add('google');picked.add('translate');$('probe').value='translate.google.com';
for(client of clients){
 batch();assert.match($('trace').textContent,/首次命中 google/);
 assert.match($('warn').textContent,/遮蔽/);
 $('bf').onclick();assert.equal(copied.split('\\n').length,2);
 assert.ok(copied.split('\\n').every(x=>x.startsWith(root+ref+'/'+client+'/')&&m.files[x.slice((root+ref+'/').length)]));
 $('bs').onclick();assert.ok(copied.startsWith(root+'stable/'));
}
$('queue').children[1].children[1].onclick();
assert.match($('trace').textContent,/首次命中 translate/);
$('probe').value='notgoogle.com';batch();assert.match($('trace').textContent,/未命中/);
for(const [net,yes,no] of [['10.0.0.0/8','10.255.255.255','11.0.0.0'],['2001:db8::/32','2001:db8::1','2001:db9::']]){
 const r={type:'IP-CIDR',value:net};
 assert.ok(matches(r,yes,ip(yes)));assert.ok(!matches(r,no,ip(no)));
}
fallback=true;batch();assert.ok($('bs').disabled);
`,ctx);
console.log('five clients, order, suffix boundary, IP and fallback passed');
