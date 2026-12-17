const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu-themes');
fs.mkdirSync(dir,{recursive:true});
const slint=require('slint-ui');
const list=m=>Array.from({length:m.rowCount()},(_,i)=>m.rowData(i));
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const src=`import { RMenuListProvider, MenuEntry } from "fluent-menu.slint";
export component Probe inherits Window {
 out property <string> enter: Key.Return;
 out property <string> kspace: Key.Space;
 out property <string> kup: Key.UpArrow;
 out property <string> kdown: Key.DownArrow;
 out property <string> khome: Key.Home;
 out property <string> ctrl: Key.Control;
 out property <string> alt: Key.Alt;
 out property <string> shift: Key.Shift;
 in-out property <[MenuEntry]> rows <=> host.items;
 in property <bool> controlled;
 callback changed-items(string,[string]);
 callback invoked(string);
 public function request(i:int) { host.pick(i); }
 host := RMenuListProvider {
  controlled-checks: root.controlled;
  invoked(id) => {root.invoked(id);}
  checked-value-change(name,values) => { root.changed-items(name,values); }
 }
}`;
const Probe=slint.loadSource(src.replace('public function request', 'public function activate(){host.focus();} out property <int> cursor:host.active; public function request'),path.resolve(__dirname,'../base/menu-probe.slint'),{style:'fluent',quiet:true}).Probe;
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
   if(!wide){
    t.search=[];
    const entries=p.locator('[aria-checked]');
    await entries.first().focus();
    for(const key of ['Control+a','Alt+a','Shift+A','a','l','2','9','z','z','q']){
     await p.keyboard.press(key);
     const index=await entries.evaluateAll(all=>all.indexOf(document.activeElement));
     assert(index>=0);t.search.push({key,index});
    }
    assert.deepEqual(await p.evaluate(()=>window.events),[]);
    t.activation=[];
    for(const action of ['Home','+Space','+Space','-Space','+Space','ArrowDown','-Space',
     '+Space','ArrowDown','-Space','+Enter','+Enter','-Enter','+Space','ArrowDown','ArrowUp','-Space',
     'ArrowDown','ArrowDown','+Space','-Space','ArrowDown','ArrowDown','+Space','-Space']){
     const method=action[0]==='+'?'down':action[0]==='-'?'up':'press';
     await p.keyboard[method](method==='press'?action:action.slice(1));
     const snapshot=await entries.evaluateAll(all=>({index:all.indexOf(document.activeElement),
      checked:all.map(el=>el.getAttribute('aria-checked')==='true'),events:window.events,invocations:window.invocations}));
     t.activation.push({action,...snapshot});
    }
    await p.evaluate(t=>show({...t,id:'reset'+t.id}),t);
   }
   for(const i of [1,2,0,0,3,5,4,4,6,6,7,2,0,3,7,0])t.steps.push(await p.evaluate(i=>step(i),i));
   tests.push(t);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'order.json'),JSON.stringify(tests));return tests;
}
async function search(w,steps){
 for(const {key,index} of steps){
  const parts=key.split('+'),text=parts.pop(),mod={Control:w.ctrl,Alt:w.alt,Shift:w.shift}[parts[0]];
  const send=(type,text)=>w.window.dispatchEvent({type,text});
  if(mod)send('key-pressed',mod);
  send('key-pressed',text);send('key-released',text);
  if(mod)send('key-released',mod);
  await wait(10);
  assert.equal(w.cursor,index,'Focus after '+key);
 }
}
async function activation(w,t,log){
 const keys={Home:w.khome,Space:w.kspace,Enter:w.enter,ArrowUp:w.kup,ArrowDown:w.kdown};
 const calls=[];w.invoked=id=>calls.push(id);
 for(const {action,index,checked,events,invocations} of t.activation){
  const text=keys[action.replace(/^[+-]/,'')];
  if(!action.startsWith('-'))w.window.dispatchEvent({type:'key-pressed',text});
  if(!action.startsWith('+'))w.window.dispatchEvent({type:'key-released',text});
  await wait(25);
  const msg='case '+t.id+' '+action+' on '+index;
  assert.equal(w.cursor,index,msg);
  assert.deepEqual(log,events,msg);
  assert.deepEqual(calls,invocations,msg);
  assert.deepEqual(list(w.rows).map(r=>r.checked),checked,msg);
 }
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
   w.show();w.window.dispatchEvent({type:'window-active-changed',active:true});w.activate();
   await search(w,t.search);assert.deepEqual(events,t.steps.at(-1).events);w.hide();
   const panel=new Popup(),log=[];
   panel.rows=model();panel.controlled=t.controlled;
   panel.changed_items=(name,values)=>log.push([name,list(values)]);
   const key=text=>{for(const type of ['key-pressed','key-released'])panel.window.dispatchEvent({type,text})};
   await wait(50);panel.window.dispatchEvent({type:'window-active-changed',active:true});
   panel.open();await wait(60);
   await search(panel,t.search);assert.deepEqual(log,[]);
   for(const step of t.steps){
    key(panel.home);
    for(let i=0;i<step.i;i++)key(panel.down);
    assert.equal(panel.cursor,step.i);
    key(panel.space);await wait(25);
    assert.deepEqual(log,step.events,'popup '+t.id+' item '+step.i);
    assert.deepEqual(list(panel.rows).map(r=>r.checked),step.checked);
   }
   panel.hide();
   for(const Ctor of [Probe,Popup]){
    const target=new Ctor(),changes=[];
    target.controlled=t.controlled;target.rows=model();
    target.changed_items=(name,values)=>changes.push([name,list(values)]);
    target.show();await wait(35);target.window.dispatchEvent({type:'window-active-changed',active:true});
    if(Ctor===Probe)target.activate();else target.open();
    await wait(50);
    try{await activation(target,t,changes)}finally{target.hide()}
   }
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
 console.log(report.length,'list steps, 64 popup steps, 80 search steps, 200 activation steps, snapshots and burst checks passed');
}
(async()=>{
 const tests=process.argv.includes('--native')?vmUtf8.json(path.join(dir,'order.json')):await baseline();
 if(process.platform==='win32'&&!process.argv.includes('--private-desktop')){
  const log=path.join(dir,'order-error.log');
  fs.writeFileSync(log,'');
  const child=require('node:child_process').spawnSync('python',['-c',
   "import sys;sys.path.insert(0,'reference');from hidden_viewer import run_hidden;run_hidden(sys.argv[1],sys.argv[2],'--native','--private-desktop',timeout=100)",
   process.execPath,__filename],{cwd:path.resolve(__dirname,'..'),stdio:'inherit'});
  if(child.status!==0)throw Error(fs.readFileSync(log,'utf8')||child.error||'Private desktop replay failed');
  console.log('Menu list, popup, first-character search, activation and burst checks passed');
  return;
 }
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{await replay(tests)}finally{slint.quitEventLoop()}
})().catch(e=>{fs.writeFileSync(path.join(dir,'order-error.log'),e.stack);console.error(e);process.exitCode=1});
