const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const slint=require('slint-ui');
const parents=[-1,0,...Array(94).fill(1),0,-1];
const model=parents.map((p,i)=>({value:String(i),parentValue:p<0?undefined:String(p)}));
const sequence=[0,1,1,95,96,0,0,97,97,1,2,95,0,96,1,97,0];
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'tree-select.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function reference(browser,single){
 const p=await browser.newPage();
 try {
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(o=>show(o),{single,trace:true,model});
  const rows=p.locator('[role=treeitem]');
  await rows.first().waitFor();
  await rows.first().focus();
  for(const key of ['ArrowRight','ArrowDown','ArrowRight'])await p.keyboard.press(key);
  assert.equal(await rows.count(),model.length);
  const result=[];
  for(const i of sequence){
   await rows.nth(i).locator('input').evaluate(el=>el.click());
   const state=await rows.evaluateAll(nodes=>({
    log:window.changes.join(''),
    marks:nodes.map(n=>({true:'1',false:'0',mixed:'m'})[n.ariaChecked??n.ariaSelected]).join('')
   }));
   assert.equal(state.marks.length,model.length);
   if(state.log!==result.at(-1)?.log) result.push(state);
  }
  return result;
 }finally{await p.close()}
}
const source=`
import { RTreeChecks, TreeMark } from "../base/tree-checks.slint";
export component Burst inherits Window {
 in property<bool> single;
 out property<bool> busy: checks.busy;
 out property<string> log;
 callback snapshot();
 public function mark(i:int)->string {
  return checks.items[i].mark == TreeMark.on ? "1" : checks.items[i].mark == TreeMark.mixed ? "m" : "0";
 }
 public function toggle(i:int)->bool { return checks.toggle(i); }
 public function assign(i:int,b:bool)->bool { return checks.set-checked(i,b); }
 checks := RTreeChecks {
  single:root.single;
  items:[${parents.map(p=>'{parent-index:'+p+'}').join(',')}];
  committed(i,b)=>{root.log += i + (b ? "+" : "-");root.snapshot();}
 }
}`;
const {Burst}=slint.loadSource(source,path.join(__dirname,'burst.slint'),{style:'fluent',quiet:true});
async function drain(ui){
 const start=performance.now();
 while(ui.busy){
  assert.ok(performance.now()-start<10000,'selection timeout');
  await new Promise(resolve=>setTimeout(resolve,2));
 }
}
async function warmup(){
 const ui=new Burst();
 const log=[];
 ui.snapshot=()=>{
  log.push(ui.log);
  if(log.length===1)assert.equal(ui.assign(97,true),true);
 };
 assert.equal(ui.assign(0,true),true);
 assert.equal(ui.assign(0,false),true);
 await drain(ui);
 assert.deepEqual(log,['0+','0+0-','0+0-97+']);
 assert.equal(ui.mark(97),'1');
 assert.equal(ui.mark(95),'0');
}
async function native(single,expected){
 const ui=new Burst({single});
 const result=[];
 ui.snapshot=()=>result.push({log:ui.log,marks:parents.map((_,i)=>ui.mark(i)).join('')});
 assert.equal(ui.toggle(-1),false);
 assert.equal(ui.assign(model.length,true),false);
 const start=performance.now();
 for(const i of sequence)assert.equal(ui.toggle(i),true);
 assert.equal(ui.busy,true);
 await drain(ui);
 assert.deepEqual(result,expected);
 console.log(single?'single':'multi',result.length,'commits x',model.length,'marks matched in',Math.round(performance.now()-start),'ms with tracing');
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 const traces=[];
 try{for(const single of [false,true])traces.push(await reference(browser,single))}
 finally{await browser.close()}
 slint.runEventLoop({quitOnLastWindowClosed:false});
 const start=performance.now();
 try{
  await warmup();
  console.log('startup and assignment warmup',Math.round(performance.now()-start),'ms');
  for(let round=0;round<3;round++){
   await native(false,traces[0]);
   await native(true,traces[1]);
  }
 }
 finally{slint.quitEventLoop()}
})().catch(e=>{console.error(e);process.exitCode=1});
