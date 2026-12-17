const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu-provider');
fs.mkdirSync(dir,{recursive:true});
const slint=require('slint-ui');
const list=m=>Array.from({length:m.rowCount()},(_,i)=>m.rowData(i));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const file=path.resolve(__dirname,'../gallery/only-menu-provider.slint');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {out property <string> down: Key.DownArrow;out property <string> space: Key.Space;out property <string> esc: Key.Escape;');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).MenuPages;
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'menu-order.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const tests=[];
 try{
  const p=await browser.newPage();await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  for(const controlled of [false,true])for(const wide of [false,true]){
   const rows=['grid','guides','small','large','auto','disabled','offpage','grid'].map((id,i)=>({name:i===2||i===3?'size':i===4?'live':i===7?'other':'view',id,label:id,disabled:i===5,kind:i===2||i===3?'radio':i===4?'toggle':'checkbox'}));
   const initial={view:['offpage',...(wide?Array.from({length:142},(_,i)=>'hidden'+i):[]),'grid'],size:['small'],live:['auto'],other:['grid']};
   const t={id:tests.length,initial,controlled,steps:[]};
   const pages=[[1,3,5],[6,0,4,2,7],[3,1,5],[7,6,4,2,0,1,3]];
   for(const [page,i] of [[0,0],[0,1],[0,2],[1,0],[1,3],[1,4],[2,1],[2,1],[3,2],[3,4],[3,4],[3,6],[3,1]]){
    const data=pages[page].map(k=>rows[k]);
    await p.evaluate(o=>show(o),{id:t.id,rows:data,initial,controlled,keep:t.steps.length>0});
    const before=await p.evaluate(()=>[...document.querySelectorAll('[aria-checked]')].map(el=>el.getAttribute('aria-checked')==='true'));
    const step=await p.evaluate(i=>step(i),i);
    t.steps.push({...step,before,rows:data});
   }
   tests.push(t);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'pages.json'),JSON.stringify(tests));return tests;
}
async function settle(w){
 await wait(15);
 for(let i=0;w.busy&&i<100;i++)await wait(10);
 assert(!w.busy);
}
async function replay(tests){
 const report=[];
 for(const t of tests)for(const popup of [false,true]){
  const w=new Probe(),events=[],retained=[];
  w.controlled=t.controlled;
  w.values=new slint.ArrayModel(Object.entries(t.initial).flatMap(([name,vs])=>vs.map(id=>({name,id}))));
  w.changed_items=(name,v)=>{events.push([name,list(v)]);retained.push(v)};
  const key=text=>{for(const type of ['key-pressed','key-released'])w.window.dispatchEvent({type,text})};
  w.window.dispatchEvent({type:'window-active-changed',active:true});
  for(const [idx,s] of t.steps.entries()){
   w.rows=new slint.ArrayModel(s.rows);await settle(w);
   const check=()=>list(w.projected).map(r=>r.checked);
   const msg=[t.id,popup,idx].join('/');
   assert.deepEqual(check(),s.before,'before '+msg);
   if(popup){
    w.open();await wait(25);
    for(let i=0;i<s.i;i++)key(w.down);
    key(w.space);
   }else w.request(s.i);
   await settle(w);
   assert.deepEqual(events,s.events,'events '+msg);
   assert.deepEqual(check(),s.checked,'after '+msg);
   report.push({case:t.id,popup,step:idx,expected:s.events.at(-1),actual:events.at(-1),visible:check()});
   if(popup){key(w.esc);await wait(15)}
  }
  assert.deepEqual(retained.map(list),events.map(e=>e[1]));
  if(!popup){
   events.length=0;
   w.values=new slint.ArrayModel(Object.entries(t.initial).flatMap(([name,vs])=>vs.map(id=>({name,id}))));
   for(const [from,to] of [[0,3],[3,6],[6,8],[8,13]]){
    w.rows=new slint.ArrayModel(t.steps[from].rows);await settle(w);
    for(const s of t.steps.slice(from,to))w.request(s.i);
    const next=t.steps[to]?.rows||t.steps[0].rows;
    w.rows=new slint.ArrayModel(next);await settle(w);
    assert.deepEqual(events,t.steps[to-1].events,'queued events '+t.id+'/'+from);
    if(to<13)assert.deepEqual(list(w.projected).map(r=>r.checked),t.steps[to].before,'queued projection');
   }
   w.values=new slint.ArrayModel([{name:'view',id:'guides'}]);await settle(w);
   assert.deepEqual(list(w.projected).map(r=>r.checked),[true,false,false]);
   w.values=new slint.ArrayModel([{name:'size',id:'large'}]);await settle(w);
   assert.deepEqual(list(w.projected).map(r=>r.checked),[false,true,false]);
   w.show();await wait(100);
   const rows=new slint.ArrayModel(Array.from({length:19},(_,i)=>({name:'a',id:String(i),label:'Item '+i,kind:'checkbox'})));
   const values=new slint.ArrayModel(Array.from({length:9},(_,i)=>({name:'a',id:String(i)})));
   w.rows=rows;w.values=values;await settle(w);
   const prior=events.length;
   values.setRowData(8,{name:'a',id:'18'});await settle(w);
   assert.equal(w.projected.rowData(8).checked,false);
   assert.equal(w.projected.rowData(18).checked,true);
   const last=rows.rowData(18),first=rows.rowData(0);
   rows.setRowData(0,last);rows.setRowData(18,first);rows.setRowData(9,{...rows.rowData(9),label:'New label',disabled:true});
   await settle(w);
   assert.equal(w.projected.rowData(0).id,'18');
   assert.equal(w.projected.rowData(18).checked_order,1);
   assert.equal(w.projected.rowData(9).label,'New label');
   assert.equal(w.projected.rowData(9).disabled,true);
   assert.equal(events.length,prior);w.hide();
  }
 }
 assert.equal(report.length,104);
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(report,null,2));
 console.log(report.length,'page transitions, 16 queued batches and 8 value replacements passed');
}
(async()=>{
 const tests=process.argv.includes('--native')?vmUtf8.json(require('node:path').resolve(__dirname,'../.local/menu-provider/pages.json')):await baseline();
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{await replay(tests)}finally{slint.quitEventLoop()}
})().catch(e=>{console.error(e);process.exitCode=1});
