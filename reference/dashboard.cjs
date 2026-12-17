const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path');
const catalog=vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/react-v9.json'));
const root=path.join(__dirname,'..'),out=path.join(root,'.local');
fs.mkdirSync(out,{recursive:true});
const aliases={Combobox:'REditableCombobox',Dropdown:'RFluentDropdown',DataGrid:'RFluentDataGrid',Dialog:'RFluentDialog',Input:'RInput',Textarea:'RTextArea',Checkbox:'RCheckBox',Menu:'RMenuProvider',Tree:'RFlatTree',Popover:'RPopoverTrigger',Button:'RFluentButton'};
const native=new Map();
for(const file of fs.readdirSync(path.join(root,'base')).filter(n=>n.endsWith('.slint'))){
 const source=vmUtf8.read(path.join(root,'base',file));
 for(const m of source.matchAll(/export component (\w+)/g))native.set(m[1],file);
}
const webSource=vmUtf8.read(path.join(__dirname,'render-root.jsx'));
const rows=catalog.components.map(c=>{
 const type=aliases[c.name]||'R'+c.name,file=native.get(type);
 const web=!file&&['SSRProvider','RendererProvider'].includes(c.name)&&webSource.includes('<'+c.name);
 return {...c,web,impl:file?'base/'+file+' · '+type:web?'React DOM · reference/render-root.jsx · '+c.name:'',status:web?'Web reference only':file?'Implemented, verification pending':'Unimplemented'};
});
const ready=rows.filter(r=>r.impl&&!r.web).length;
const webCount=rows.filter(r=>r.web).length,missing=rows.length-ready-webCount;
const md='# Fluent UI React v9 component inventory\n\nEnglish · [简体中文](coverage.zh-CN.md)\n\n'+catalog.version+' exports '+rows.length+' components and providers. '+ready+' have native entries or corresponding structures, '+webCount+' are integrated only in the React DOM reference, and '+missing+' are unmapped. An entry does not establish visual, behavioral or API parity. Roles come from public declarations. Open .local/coverage.html for details.\n\n| Name | Package | Own properties | Implementation or integration |\n|---|---|---:|---|\n'+rows.map(r=>'| '+r.name+' | '+r.source+' | '+Object.keys(r.properties).length+' | '+(r.impl||'Unimplemented')+' |').join('\n')+'\n';
fs.writeFileSync(path.join(root,'catalog/coverage.md'),md);
const html=`<!doctype html><html lang="en"><meta charset="utf-8"><title>Rufluent · Component inventory</title>
<style>body{max-width:1200px;margin:auto;padding:32px;background:#fafafa;color:#242424;font:14px/1.5 "Segoe UI","Microsoft YaHei UI",sans-serif}summary{display:grid;grid-template-columns:24% 30% 16% 30%;padding:14px;cursor:pointer}details{background:white;border-bottom:1px solid #eee}details[open] summary{background:#ebf3fc}code{overflow-wrap:anywhere}section{padding:16px}input,select{padding:8px;border:1px solid #ccc;border-radius:4px;margin:10px 10px 16px 0}td{padding:6px;vertical-align:top}b{color:#0f6cbd}</style>
<h1>Rufluent / Fluent React ${catalog.version}</h1><p>Native entries ${ready} · Web reference only ${webCount} · Unmapped ${missing} · Total ${rows.length}  Expand a component to inspect its React declaration. Visual and behavioral verification is separate.</p>
<input id="q" placeholder="Filter by component or package"><select id="f"><option>All</option><option>Native entries</option><option>Web reference only</option><option>Unimplemented</option></select><span id="count"></span><main></main>
<script>const rows=${JSON.stringify(rows).replaceAll('<','\\u003c')},hosts=${JSON.stringify(catalog.hostProperties).replaceAll('<','\\u003c')};
const add=(p,t,s)=>{const el=document.createElement(t);el.textContent=s;p.append(el);return el};
function paint(){
 const main=document.querySelector('main');main.replaceChildren();let n=0;
 for(const r of rows){
  if(!(r.name+' '+r.source).toLowerCase().includes(q.value.toLowerCase())||f.selectedIndex===1&&(!r.impl||r.web)||f.selectedIndex===2&&!r.web||f.selectedIndex===3&&r.impl)continue;
  n++;const d=add(main,'details',''),h=add(d,'summary','');add(h,'b',r.name);add(h,'span',r.source);add(h,'span',r.role);add(h,'span',r.impl||r.status);
  d.ontoggle=()=>{if(!d.open||d.childElementCount>1)return;const section=add(d,'section','');add(section,'code',r.signature);
   for(const [title,list] of [['Component properties',Object.entries(r.properties)],['Inherited properties',r.inherited.map(i=>[hosts[i].name,hosts[i]])]]){
    add(section,'h3',title+' · '+list.length);const t=add(section,'table','');
    for(const [k,p] of list){const tr=add(t,'tr','');add(tr,'td',k+(p.required?' *':''));add(add(tr,'td',''),'code',p.type)}
   }
  }
 }
 document.querySelector('#count').textContent=n+' entries';
}
q.oninput=f.onchange=paint;paint()</script></html>`;
fs.writeFileSync(path.join(out,'coverage.html'),html);console.log(ready,'native mappings,',webCount,'Web integrations out of',rows.length);
