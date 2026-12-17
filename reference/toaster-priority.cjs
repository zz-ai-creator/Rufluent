const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local');
const file=path.join(dir,'toaster-priority.json');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const items=[['First',8],['Default'],['Half',0.5],['Negative',-0.75],['Quarter',0.25],['Equal',0.25],['Zero',0]];
async function react(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toaster.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({reducedMotion:'reduce'});
  p.setDefaultTimeout(3000);
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  const results=[];
  for(const overlap of [false,true]){
   await p.evaluate(id=>show({id,limit:1,defaultPriority:-0.5}),String(overlap));
   await p.waitForFunction(()=>window.ready);
   await p.evaluate(rows=>rows.forEach(([id,priority])=>add(id,'bottom',priority)),items);
   const order=[];
   for(let i=0;i<items.length+Number(overlap);i++){
    await p.waitForFunction(n=>events.filter(e=>e[1]==='visible').length===n,i+1);
    const id=await p.evaluate(()=>events.filter(e=>e[1]==='visible').at(-1)[0]);
    assert((await p.locator('.fui-ToastTitle').allTextContents()).includes(id));
    order.push(id);
    await p.evaluate(id=>api.dismissToast(id),id);
    if(overlap&&i===0){await p.waitForTimeout(80);await p.evaluate(()=>add('During exit','bottom',99));}
   }
   await p.waitForFunction(()=>!document.querySelector('.fui-ToastTitle'));
   const lifecycle=await p.evaluate(()=>events);
   results.push({order,lifecycle});
  }
  return results;
 }finally{await browser.close()}
}
async function run(){
 if(!process.argv.includes('--private-desktop')){
  fs.mkdirSync(dir,{recursive:true});
  if(!process.argv.includes('--replay'))fs.writeFileSync(file,JSON.stringify(await react()));
  fs.writeFileSync(file+'.log','');
  const child=require('node:child_process').spawnSync('python',['-c',
   "import sys,shutil;sys.path.insert(0,'reference');from hidden_viewer import run_hidden;run_hidden(shutil.which('node'),'reference/toaster-priority.cjs','--private-desktop',timeout=90)"],
   {cwd:path.resolve(__dirname,'..'),stdio:'inherit'});
  console.log(fs.readFileSync(file+'.log','utf8'));assert.equal(child.status,0);return;
 }
 const expected=JSON.parse(fs.readFileSync(file,'utf8'));
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
 import { RToaster,ToastPosition } from "../base/toaster.slint";
 export component Probe inherits Window {
  width:500px;height:520px;
  callback event(int,string);
  t:=RToaster {
   limit:1;priority:-0.5;position:bottom;timeout:-1ms;animated:true;reduced-motion:true;
   status(i,s)=>{root.event(i,s);}
  }
  public function add(s:string,p:float)->int{return t.enqueue({heading:s},ToastPosition.bottom,p,-1ms);}
  public function standard(s:string)->int{return t.dispatch({heading:s});}
  public function remove(i:int){t.dismiss(i);}
 }`,path.join(__dirname,'priority.slint'),{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const [n,{order:sequence,lifecycle}] of expected.entries()){
   const w=new Probe(),visible=[],names=[],events=[];
   w.event=(i,s)=>{events.push([i,s]);if(s==='visible')visible.push(i)};w.show();await wait(60);
   for(const [s,p] of items)names[p===undefined?w.standard(s):w.add(s,p)]=s;
   for(const [i,s] of sequence.entries()){
    const start=Date.now();
    while(!visible.length&&Date.now()-start<2500)await wait(10);
    const id=visible.shift();assert.equal(names[id],s);
    w.remove(id);
    if(n&&i===0){await wait(80);names[w.add('During exit',99)]='During exit';}
   }
   await wait(500);assert.deepEqual(visible,[]);w.hide();
   assert.deepEqual(events.map(([i,s])=>[names[i],s]),lifecycle);
   fs.appendFileSync(file+'.log',JSON.stringify(sequence)+'\n');
  }
 }finally{slint.quitEventLoop()}
}
run().catch(error=>{if(process.argv.includes('--private-desktop'))fs.appendFileSync(file+'.log',String(error.stack));console.error(error);process.exitCode=1});
