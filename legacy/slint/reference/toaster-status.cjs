const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const positions=['bottom-start','bottom','bottom-end','top-start','top','top-end'];
const full=process.argv.includes('--positions');
const scenarios=full?Object.fromEntries(positions.map(position=>['multi:'+position,['A','B','C','escape','all']])):{
 multiEscape:['A','B','C','escape','all'],
 multiClear:['A','B','C','all'],
 controller:['A','B','C','dismiss:B','dismiss:A','all'],
 trigger:['A','B','C','close','close','close'],
 escape:['A','B','C','escape','all'],
 clear:['A','B','C','all','D','all']
};
const mixed=['top','bottom-end','top-end','bottom-start','top-start','bottom','top'];
if(full)scenarios.mixed=['A','B','C','D','E','F','G','escape'];
const capacity=id=>id==='mixed'?mixed.length:id.startsWith('multi')?2:1;
const position=(id,s)=>id==='mixed'?mixed[s.charCodeAt(0)-65]:full?id.split(':')[1]:'bottom-end';
const settle=(id,s)=>s==='escape'?1450:s==='C'&&id!=='mixed'?100:800;
async function trace(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toaster.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 const result={};
 try{
  const p=await browser.newPage({reducedMotion:full?'no-preference':'reduce'});
  p.setDefaultTimeout(4000);
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const [id,steps] of Object.entries(scenarios)){
   await p.evaluate(options=>show(options),{id,limit:capacity(id)});
   await p.waitForFunction(()=>window.ready);
   result[id]=[];
   for(const step of steps){
    if(step==='close')await p.locator('.fui-Link').first().click();
    else if(step==='escape')await p.locator('.fui-Link').first().press('Escape');
    else await p.evaluate(([s,position])=>{
     if(s==='all')api.dismissAllToasts();
     else if(s.startsWith('dismiss:'))api.dismissToast(s.slice(-1));
     else add(s,position);
    },[step,position(id,step)]);
    await p.waitForTimeout(full?settle(id,step):750);
    result[id].push(await p.evaluate(()=>[events.splice(0),[...document.querySelectorAll('.fui-ToastTitle')].map(e=>e.textContent)]));
   }
  }
 }finally{await browser.close()}
 return result;
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function run(){
 const fs=require('node:fs'),file=path.resolve(__dirname,full?'../.local/toast-positions.json':'../.local/toast-status.json');
 if(!process.argv.includes('--private-desktop')){
  fs.mkdirSync(path.dirname(file),{recursive:true});
  if(!process.argv.includes('--replay'))fs.writeFileSync(file,JSON.stringify(await trace()));
  fs.writeFileSync(file+'.log','Native verification did not finish');
  const result=require('node:child_process').spawnSync('python',['-c',
   "import sys,shutil;sys.path.insert(0,'reference');from hidden_viewer import run_hidden;run_hidden(shutil.which('node'),'reference/toaster-status.cjs','--private-desktop',*sys.argv[1:],timeout=150)",...(full?['--positions']:[])],
   {cwd:path.resolve(__dirname,'..'),stdio:'inherit'});
  console.log(fs.readFileSync(file+'.log','utf8'));
  assert.equal(result.status,0);
  return;
 }
 const expected=JSON.parse(fs.readFileSync(file,'utf8'));
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
 import { RToaster,ToastPosition } from "../base/toaster.slint";
 export component Probe inherits Window {
  width:500px;height:500px;
  in property <bool> motion;
  in property <bool> reduced;
  in-out property <int> placement;
  in property <int> capacity;
  callback event(int,string);
  out property <int> count:t.showing;
  out property <int> pending:t.waiting;
  out property <string> escape:Key.Escape;
  t:=RToaster {limit:root.capacity;animated:root.motion;reduced-motion:root.reduced;
   position:[ToastPosition.bottom-start,ToastPosition.bottom,ToastPosition.bottom-end,
    ToastPosition.top-start,ToastPosition.top,ToastPosition.top-end][root.placement];timeout:-1ms;
   status(id,s)=>{root.event(id,s);}
  }
  public function add(s:string)->int{return t.dispatch({heading:s,trigger:"Dismiss"});}
  public function remove(i:int){t.dismiss(i);}
  public function close(i:int){t.close(i);}
  public function clear(){t.dismiss-all();}
  public function activate(){t.focus-latest();}
 }`,path.join(__dirname,'toast-status.slint'),{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const motion of full?[true]:[false,true])for(const [id,steps] of Object.entries(scenarios)){
   const w=new Probe({motion,reduced:!full,capacity:capacity(id)}),events=[],names=[],shown=new Set();
   w.event=(i,status)=>{events.push([i,status]);if(status==='visible')shown.add(i);if(status==='unmounted')shown.delete(i)};
   w.show();await wait(60);
   w.window.dispatchEvent({type:'window-active-changed',active:true});
   for(const [i,step] of steps.entries()){
    if(step==='close')w.close([...shown][0]);
    else if(step==='escape'){
     w.activate();await wait(40);
     for(const type of ['key-pressed','key-released'])w.window.dispatchEvent({type,text:w.escape});
    }else if(step==='all')w.clear();
    else if(step.startsWith('dismiss:'))w.remove(names.indexOf(step.slice(-1)));
    else {w.placement=positions.indexOf(position(id,step));names[w.add(step)]=step;}
    await wait(full?settle(id,step):motion?780:60);
    const actual=[events.splice(0).map(([k,s])=>[names[k],s]),[...shown].map(k=>names[k]).sort()];
    const [callbacks,visible]=expected[id][i];
    assert.deepEqual(actual,[callbacks,[...visible].sort()],id+' '+step+' '+motion);
    assert.equal(w.count,shown.size);
    if(step==='all')assert.equal(w.pending,0);
   }
   w.hide();
  }
 }catch(error){
  fs.writeFileSync(file+'.log',require('node:util').inspect(error,{depth:8}));
  throw error;
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(file+'.log',full?'Full motion toast status matched React at six positions':'Toast status matched React with reduced and disabled motion');
}
run().catch(e=>{console.error(e);process.exitCode=1});
