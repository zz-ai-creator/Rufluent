const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu-themes');
fs.mkdirSync(dir,{recursive:true});
const slint=require('slint-ui');
const list=m=>Array.from({length:m.rowCount()},(_,i)=>m.rowData(i));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const src=`import { RMenuListProvider, MenuEntry } from "fluent-menu.slint";
export component Probe inherits Window {
 in-out property <[MenuEntry]> rows <=> host.items;
 in property <bool> controlled;
 callback changed-items(string,[string]);
 public function request(i:int) { host.pick(i); }
 host := RMenuListProvider {
  controlled-checks: root.controlled;
  checked-value-change(name,values) => { root.changed-items(name,values); }
 }
}`;
const Probe=slint.loadSource(src,path.resolve(__dirname,'../base/menu-probe.slint'),{style:'fluent',quiet:true}).Probe;
const popupSource=src.replace('import { RMenuListProvider, MenuEntry }','import { RMenuTrigger } from "menu-trigger.slint"; import { MenuEntry }')
 .replace('host := RMenuListProvider {','host := RMenuTrigger { label:"View"; width:80px; height:32px; persist-on-item-click:true;')
 .replace('public function request(i:int) { host.pick(i); }',`
 width:320px; height:400px;
 public function open() { host.open(true); }
 out property <int> cursor: host.active-index;
 out property <string> home: Key.Home;
 out property <string> down: Key.DownArrow;
 out property <string> space: Key.Space;
 `);
const Popup=slint.loadSource(popupSource,path.resolve(__dirname,'../base/menu-popup-probe.slint'),{style:'fluent',quiet:true}).Probe;
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-order.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const tests=[];
 try{
  const p=await browser.newPage();await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  for(const controlled of [false,true])for(const wide of [false,true])for(const empty of [false,true]){
   const rows=['z','locked','2','10','alpha','A','Z','9',...(wide?Array.from({length:70},(_,i)=>String(100+i)):[])].map((id,i)=>({name:i===4||i===5?'size':i===6?'auto':'view',id,disabled:i===1,kind:i===4||i===5?'radio':i===6?'toggle':'checkbox'}));
   const initial=empty?{}:{view:['10','z',...rows.slice(10).filter((_,i)=>i%2===0).reverse().map(x=>x.id)],size:['A'],auto:['Z']};
   const t={id:tests.length,rows,initial,controlled,steps:[]};
   await p.evaluate(t=>show(t),t);
   for(const i of [1,2,0,0,3,5,4,4,6,6,7,2,0,3,7,0])t.steps.push(await p.evaluate(i=>step(i),i));
   tests.push(t);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'order.json'),JSON.stringify(tests));return tests;
}
async function replay(tests){
 const report=[];
 for(const t of tests){
  const model=()=>new slint.ArrayModel(t.rows.map(r=>{
   const rank=(t.initial[r.name]||[]).indexOf(r.id);
   return {...r,checked:rank>=0,checked_order:rank+1,label:r.id};
  }));
  const w=new Probe(),events=[],retained=[];
  w.controlled=t.controlled;w.rows=model();
  w.changed_items=(name,values)=>{events.push([name,list(values)]);retained.push(values)};
  await wait(25);
  for(const step of t.steps){
   w.request(step.i);await wait(t.rows.length>32?40:6);
   assert.deepEqual(events,step.events,'case '+t.id+' step '+t.steps.indexOf(step));
   assert.deepEqual(list(w.rows).map(r=>r.checked),step.checked);
   report.push({case:t.id,controlled:t.controlled,size:t.rows.length,index:step.i,expected:step.events.at(-1),actual:events.at(-1)});
  }
  assert.deepEqual(retained.map(list),events.map(e=>e[1]));
  if(t.rows.length<=32){
   const panel=new Popup(),log=[];
   panel.rows=model();panel.controlled=t.controlled;
   panel.changed_items=(name,values)=>log.push([name,list(values)]);
   const key=text=>{for(const type of ['key-pressed','key-released'])panel.window.dispatchEvent({type,text})};
   await wait(50);panel.window.dispatchEvent({type:'window-active-changed',active:true});
   panel.open();await wait(60);
   for(const step of t.steps){
    key(panel.home);
    for(let i=0;i<step.i;i++)key(panel.down);
    assert.equal(panel.cursor,step.i);
    key(panel.space);await wait(25);
    assert.deepEqual(log,step.events,'popup '+t.id+' item '+step.i);
    assert.deepEqual(list(panel.rows).map(r=>r.checked),step.checked);
   }
   panel.hide();
  }
  if(t.rows.length>32){
   w.rows=model();await wait(30);events.length=0;
   for(const s of t.steps)w.request(s.i);
   await wait(700);assert.deepEqual(events,t.steps.at(-1).events,'burst '+t.id);
   events.length=0;w.request(0);w.request(3);w.rows=model();
   await wait(70);assert.equal(events.length,0,'stale model');
  }
 }
 assert.equal(report.length,128);
 fs.writeFileSync(path.join(dir,'order-results.json'),JSON.stringify(report,null,2));
 console.log(report.length,'list steps, 64 popup steps, snapshots and burst checks passed');
}
(async()=>{
 const tests=process.argv.includes('--native')?vmUtf8.json(require('node:path').resolve(__dirname,'../.local/menu-themes/order.json')):await baseline();
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{await replay(tests)}finally{slint.quitEventLoop()}
})().catch(e=>{console.error(e);process.exitCode=1});
