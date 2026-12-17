const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/accordion');
fs.mkdirSync(dir,{recursive:true});
const file=path.resolve(__dirname,'../base/accordion-probe.slint');
const slint=require('slint-ui');
const source=`import { RAccordionProvider,AccordionNavigation,AccordionEntry } from "accordion.slint";
export component Probe inherits Window {
 in-out property <[AccordionEntry]> rows <=> list.items;
 in property <bool> multiple;
 in property <bool> accept;
 in property <bool> nested;
 public function late-accept(){list.accept-toggle();}
 in property <bool> controlled;
 in property <bool> collapsible;
 callback changed-items(string,[string]);
 in property <bool> circular;
 out property <int> serial:list.serial;
 public function move-next(i:int){list.move(i,Key.DownArrow);}
 out property <int> target:list.target;
 out property <int> count:list.count;
 public function refresh-and-move(){
  list.synchronize();
  list.move(0,Key.DownArrow);
 }
 public function request(i:int){list.request(i);}
 list := RAccordionProvider {
  navigation:root.circular ? AccordionNavigation.circular : AccordionNavigation.linear;
  multiple:root.multiple; controlled:root.controlled; collapsible:root.collapsible;
  toggle-requested(i,next) => {
   if root.nested && i==0 { self.enqueue-request(1); }
   if root.nested { self.accept-toggle(); self.accept-toggle(); }
   if root.accept && self.items[i].value!="A" { self.accept-toggle(); }
  }
  open-items-requested(v,values) => { root.changed-items(v,values); }
 }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const list=m=>Array.from({length:m.rowCount()},(_,i)=>m.rowData(i));
async function run(tests){
 let total=0; const report=[];
 for(const t of tests){
  const w=new Probe(),events=[],retained=[];
  w.accept=t.accept;w.multiple=t.multiple;w.collapsible=t.collapsible;w.controlled=t.controlled;
  w.rows=new slint.ArrayModel(t.values.map(value=>({value,disabled:value==='locked',open:t.initial.includes(value)})));
  w.changed_items=(value,items)=>{events.push([value,list(items)]);retained.push(items)};
  await wait(60);
  w.refresh_and_move();
  assert.equal(w.target,2,'navigation skips disabled row');
  for(const step of t.steps){
   w.request(step.i);await wait(t.values.length>12?100:12);
   assert.equal(w.count,step.open.length,'open count after navigation '+t.id+'/'+step.i);
   assert.deepEqual(events,step.events,'events '+t.id+'/'+step.i);
   assert.deepEqual(list(w.rows).filter(x=>x.open).map(x=>x.value),step.open,'open '+t.id+'/'+step.i);
   report.push({case:t.id,accept:t.accept,multiple:t.multiple,controlled:t.controlled,collapsible:t.collapsible,rows:t.values.length,request:t.values[step.i],expected:step.events.at(-1)??null,actual:events.at(-1)??null,emitted:step.events.length>(t.steps[t.steps.indexOf(step)-1]?.events.length??0),visible:step.open});
   total++;
  }
  assert.deepEqual(retained.map(list),events.map(e=>e[1]));
 }
 for(const t of tests.filter(t=>t.multiple&&t.values.length>12)){
  const w=new Probe(),events=[];
  w.accept=t.accept;w.multiple=t.multiple;w.collapsible=t.collapsible;w.controlled=t.controlled;
  const rows=()=>new slint.ArrayModel(t.values.map(value=>({value,disabled:value==='locked',open:t.initial.includes(value)})));
  w.rows=rows();
  w.changed_items=(v,model)=>events.push([v,list(model)]);
  await wait(60);
  for(const {i} of t.steps)w.request(i);
  const expected=t.steps.at(-1).events;
  for(let n=0;n<100&&events.length<expected.length;n++)await wait(10);
  assert.deepEqual(events,expected,'burst '+t.id);
  events.length=0;
  w.request(9);w.request(10);w.rows=new slint.ArrayModel([{value:'new',open:false,disabled:false}]);
  await wait(100);assert.equal(events.length,0);
  w.request(0);await wait(20);assert.deepEqual(events,[['new',['new']]]);
  events.length=0;w.rows=rows();await wait(60);
  w.request(9);w.request(10);w.rows=rows();await wait(100);
  assert.equal(events.length,0,'same-length replacement');
  w.request(9);w.request(10);w.rows.remove(0,50);await wait(100);
  assert.equal(events.length,0,'in-place removal');
 }
 // Focus search and open-state synchronization both exceed one batch.
 for(const controlled of [false,true])for(const circular of [false,true]){
  const w=new Probe({controlled,circular}),events=[];
  w.rows=new slint.ArrayModel(Array.from({length:56},(_,i)=>({
   value:String(i),disabled:i>0&&i<55,open:i===55
  })));
  w.changed_items=(v,model)=>events.push([v,list(model)]);
  await wait(80);
  w.refresh_and_move();
  w.request(55); // Last open row is focusable but cannot collapse.
  w.request(0);
  for(let n=0;n<100&&(w.serial===0||!events.length);n++)await wait(10);
  assert.equal(w.serial,1);
  assert.equal(w.target,55);
  assert.equal(w.count,1);
  assert.deepEqual(events,[['0',['0']]]);
  assert.deepEqual(list(w.rows).filter(r=>r.open).map(r=>r.value),[controlled?'55':'0']);
  w.move_next(55);
  await wait(80);
  assert.equal(w.serial,circular?2:1);
  assert.equal(w.target,circular?0:55);
  w.refresh_and_move();
  w.rows=new slint.ArrayModel([{value:'replacement',disabled:false,open:false}]);
  await wait(80);
  assert.equal(w.serial,circular?2:1,'replacement cancels outstanding navigation');
  assert.equal(w.count,0);
 }
 console.log('Long disabled runs passed for linear and circular navigation in both control modes');
 const nested=new Probe({controlled:true,nested:true,multiple:true,collapsible:true}),ordered=[];
 nested.rows=new slint.ArrayModel([{value:'z',open:false},{value:'a',open:false}]);
 nested.changed_items=(v,model)=>ordered.push([v,list(model)]);
 await wait(50);
 nested.request(0);
 await wait(80);
 assert.deepEqual(ordered,[['z',['z']],['a',['a','z']]]);
 assert.equal(nested.count,2);
 nested.nested=false;
 nested.request(1);
 nested.late_accept();
 assert.equal(nested.count,2);
 assert.deepEqual(ordered.at(-1),['a',['z']]);
 assert.equal(total,288);
 fs.writeFileSync(path.join(dir,'order-results.json'),JSON.stringify(report,null,2));
 console.log(total,'requests, snapshots and open states matched');
}
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'accordion-order.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const tests=[];
 try{
 const p=await browser.newPage();await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
 for(const multiple of [false,true])for(const [controlled,accept] of [[false,false],[true,false],[true,true]])for(const collapsible of [false,true])for(const wide of [false,true]){
 const values=['z','locked','2','10','A','alpha','Z','9',...(wide?Array.from({length:48},(_,i)=>String(100-i)):[])];
 const initial=multiple?(wide?values.filter((_,i)=>i%2===0):['z','2']):['z'];
 const t={id:tests.length,values,initial,multiple,controlled,accept,collapsible,steps:[]};
 await p.evaluate(o=>show(o),t);
 for(const i of [1,0,5,3,4,2,0,3,2,6,7,5]){
  await p.evaluate(i=>next(i),i);
  t.steps.push(await p.evaluate(i=>({i,events,open:[...document.querySelectorAll('button')].filter(e=>e.ariaExpanded==='true').map(e=>e.textContent)}),i));
 }
 tests.push(t);
 }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'order.json'),JSON.stringify(tests));
 return tests;
}
(async()=>{
 const tests=process.argv.includes('--native')?vmUtf8.json(require('node:path').resolve(__dirname,'../.local/accordion/order.json')):await baseline();
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{await run(tests)}finally{slint.quitEventLoop()}
})().catch(e=>{console.error(e);process.exitCode=1});
