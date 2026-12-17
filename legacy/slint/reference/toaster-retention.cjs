const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..'),file=path.join(root,'base/toaster.slint');
const pauses=process.argv.includes('--pauses');
const policies=[
 ['default',false,undefined,['blur','focus']],
 ['inherit',true,undefined,['blur','focus']],
 ['opt-in',false,true,['blur','focus']],
 ['opt-out',true,false,['blur','focus']],
 ['hover',false,undefined,['enter','leave']],
 ['hover-off',false,undefined,['enter','leave'],false],
 ['hover-on',false,undefined,['enter','leave'],true],
 ['blur-leave',true,undefined,['enter','blur','leave','focus']],
 ['focus-hover',true,undefined,['blur','enter','focus','leave']],
 ['play-hover',true,undefined,['enter','pause','play','leave']],
 ['play-blur',true,undefined,['blur','pause','play','focus']],
 ['manual',true,undefined,['pause','blur','focus','play']]
];
const clocks=process.argv.includes('--clocks');
const log=path.join(root,pauses?'.local/toaster-pauses.log':clocks?'.local/toaster-clocks.log':'.local/toaster-retention.log');
const modes=['remove','pause','renew','paused-renew'];
async function reactClocks(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'toaster.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({reducedMotion:'reduce'});
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  if(pauses){
   for(const [mode,global,local,actions,hover] of policies){
    await p.mouse.move(1,1);
    await p.evaluate(({mode,global})=>show({id:mode,limit:1,pauseOnWindowBlur:global}),{mode,global});
    await p.waitForFunction(()=>window.ready);
    await p.evaluate(({local,hover})=>{
     window.times={};
     window.events={push:([id,status])=>{times[status]=performance.now()}};
     add('Timed','top',0,600,{pauseOnWindowBlur:local,pauseOnHover:hover});
    },{local,hover});
    await p.waitForFunction(()=>times.visible,null,{timeout:3000});
    await wait(80);
    for(const action of actions){
     if(action==='enter')await p.locator('.fui-Toast').hover({timeout:2000});
     else if(action==='leave')await p.mouse.move(1,1);
     else await p.evaluate(a=>{
      if(a==='pause')api.pauseToast('Timed');
      else if(a==='play')api.playToast('Timed');
      else window.dispatchEvent(new Event(a));
     },action);
     await wait(200);
    }
    await p.waitForFunction(()=>times.dismissed,null,{timeout:2500});
    const elapsed=await p.evaluate(()=>Math.round(times.dismissed-times.visible));
    fs.appendFileSync(log,JSON.stringify({engine:'React',mode,elapsed})+'\n');
   }
   return;
  }
  for(const top of [false,true])for(const mode of modes){
   await p.evaluate(id=>show({id,limit:2}),mode+top);
   await p.waitForFunction(()=>window.ready,null,{timeout:3000});
   const elapsed=await p.evaluate(async({mode,position})=>{
    const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
    const times={};
    window.events={push:([id,status])=>{if(id==='Timed')times[status]=performance.now()}};
    add('Earlier',position);add('Timed',position,0,700);
    const start=performance.now();
    while(!times.visible&&performance.now()-start<2000)await wait(10);
    if(!times.visible)throw Error('No visible callback');
    let origin=times.visible;
    await wait(260);
    const paused=mode.includes('pause'),pauseStart=performance.now();
    if(paused)api.pauseToast('Timed');
    api.dismissToast('Earlier');await wait(100);
    if(mode.includes('renew')){
     origin=performance.now();api.updateToast({toastId:'Timed',timeout:700,content:'Updated'});
    }
    if(paused){
     await wait(380);
     if(times.dismissed)throw Error('Expired during pause');
     api.playToast('Timed');
     if(mode==='paused-renew')origin=performance.now();else origin+=performance.now()-pauseStart;
    }
    while(!times.dismissed&&performance.now()-origin<1500)await wait(10);
    return Math.round(times.dismissed-origin);
   },{mode,position:top?'top':'bottom'});
   fs.appendFileSync(log,JSON.stringify({engine:'React',top,mode,elapsed})+'\n');
   assert(elapsed>=640&&elapsed<=850,mode+' '+elapsed);
  }
 }finally{await browser.close()}
}
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 if(!process.argv.includes('--private-desktop')){
  fs.mkdirSync(path.dirname(log),{recursive:true});fs.writeFileSync(log,'');
  if(clocks||pauses)await reactClocks();

  const result=require('node:child_process').spawnSync('python',['-c',
   "import sys,shutil;sys.path.insert(0,'reference');from hidden_viewer import run_hidden;run_hidden(shutil.which('node'),'reference/toaster-retention.cjs','--private-desktop',*sys.argv[1:],timeout=120)",...process.argv.slice(2)],
   {cwd:root,stdio:'inherit'});
  const report=fs.readFileSync(log,'utf8');
  console.log(report);assert.equal(result.status,0);
  if(pauses){
   const samples=report.trim().split(/\r?\n/).map(line=>JSON.parse(line));
   for(const [mode] of policies){
    const pair=samples.filter(s=>s.mode===mode);
    assert.deepEqual(pair.map(s=>s.engine),['React','Slint']);
    assert(Math.abs(pair[0].elapsed-pair[1].elapsed)<=100,JSON.stringify(pair));
   }
  }
  if(clocks){
   const samples=report.trim().split(/\r?\n/).map(line=>JSON.parse(line));
   for(const top of [false,true])for(const mode of modes){
    const pair=samples.filter(s=>s.top===top&&s.mode===mode);
    assert.deepEqual(pair.map(s=>s.engine),['React','Slint']);
    assert(Math.abs(pair[0].elapsed-pair[1].elapsed)<=100,JSON.stringify(pair));
   }
  }
  return;
 }
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const source=fs.readFileSync(file,'utf8').replace('export component RToaster inherits FocusScope {',
  'export component RToaster inherits FocusScope { out property <int> retained:entries.length;');
 const Probe=slint.loadSource(source+`
 export component Probe inherits Window {
  width:500px;height:480px;
  in property <bool> top;
  in-out property <bool> active-window:true;
  in-out property <bool> pause-blur;
  public function notify(policy:int)->int{
   return t.dispatch({heading:"Timed",blur-policy:policy==1 ? ToastBlurPolicy.pause :
    policy==2 ? ToastBlurPolicy.ignore : ToastBlurPolicy.inherit});
  }
  out property <int> retained:t.retained;
  out property <int> showing:t.showing;
  out property <int> waiting:t.waiting;
  out property <int> focused:t.focused-id;
  callback event(int,string);
  callback speech(string);
  t:=RToaster { limit:2; timeout:600ms; window-active:root.active-window; pause-on-window-blur:root.pause-blur; animated:false; external-announcer:true;
   position:root.top ? ToastPosition.top : ToastPosition.bottom;
   status(i,s)=>{root.event(i,s);}
   announce(m,u)=>{root.speech(m);}
  }
  public function add(s:string)->int{return t.enqueue({heading:s},t.position,0,-1ms);}
  public function update(i:int,s:string){t.update(i,{heading:s},-1ms);}
  public function remove(i:int){t.dismiss(i);}
  public function timed()->int{return t.enqueue({heading:"Timed"},t.position,0,700ms);}
  public function renew(i:int){t.update(i,{heading:"Updated"},700ms);}
  public function pause(i:int,b:bool){t.pause(i,b);}
  public function latest(){t.focus-latest();}
  public function clear(){t.dismiss-all();}
 }`,file,{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  if(pauses){
   for(const [mode,global,local,actions] of policies){
    const w=new Probe({top:true,pause_blur:global});
    let start,elapsed;
    w.event=(id,s)=>{
     if(s==='visible')start=performance.now();
     if(s==='dismissed')elapsed=Math.round(performance.now()-start);
    };
    w.show();await wait(80);
    const move=(x,y)=>w.window.dispatchEvent({type:'pointer-moved',position:{x,y}});
    move(1,1);
    const id=w.notify(local===undefined?0:local?1:2);
    await wait(80);
    for(const action of actions){
     if(action==='enter')move(250,40);
     else if(action==='leave')move(1,1);
     else if(action==='pause'||action==='play')w.pause(id,action==='pause');
     else w.active_window=action==='focus';
     await wait(200);
    }
    while(!elapsed&&performance.now()-start<2200)await wait(10);
    assert(elapsed,mode);
    fs.appendFileSync(log,JSON.stringify({engine:'Slint',mode,elapsed})+'\n');
    w.hide();
   }
   return;
  }
  for(const top of [false,true]){
   const w=new Probe({top}),events=[],speech=[];
   w.event=(id,s)=>events.push([id,s]);w.speech=m=>speech.push(m);
   w.show();await wait(100);
   if(clocks){
    const expired=new Map();
    w.event=(id,s)=>{if(s==='dismissed')expired.set(id,performance.now())};
    for(const mode of modes){
     const earlier=w.add('Earlier'),id=w.timed();
     let origin=performance.now();
     await wait(260);
     const pause=mode.includes('pause');
     const pauseStart=performance.now();
     if(pause)w.pause(id,true);
     w.remove(earlier);
     await wait(100);
     assert.equal(w.retained,1);
     if(mode.includes('renew')){w.renew(id);origin=performance.now()}
     if(pause){
      await wait(380);
      assert(!expired.has(id));
      w.pause(id,false);
      if(mode==='paused-renew')origin=performance.now();
      else origin+=performance.now()-pauseStart;
     }
     while(!expired.has(id)&&performance.now()-origin<1500)await wait(10);
     const elapsed=Math.round(expired.get(id)-origin);
     fs.appendFileSync(log,JSON.stringify({engine:'Slint',top,mode,elapsed})+'\n');
     assert(elapsed>=640&&elapsed<=850,mode+' '+elapsed);
     await wait(60);
    }
    w.hide();continue;
   }
   const pinned=w.add('Pinned');
   let stale=pinned;
   for(let i=0;i<128;i++){
    const id=w.add('Transient '+i);assert(id>stale);stale=id;
    await wait(12);w.remove(id);await wait(12);
    if(i%32===31)fs.appendFileSync(log,JSON.stringify({top,dispatched:i+1,retained:w.retained,rss:process.memoryUsage().rss})+'\n');
   }
   await wait(600);
   assert.equal(w.retained,1);assert.equal(w.showing,1);
   const second=w.add('Second'),third=w.add('Third');
   w.update(stale,'Stale');w.remove(stale);assert.equal(w.waiting,1);
   w.update(third,'Promoted');w.remove(second);await wait(150);
   assert.equal(w.retained,2);assert.equal(w.waiting,0);
   assert.equal(speech.at(-1),'Promoted');
   assert.deepEqual(events.at(-1),[third,'visible']);
   w.latest();await wait(40);assert.equal(w.focused,third);
   w.remove(pinned);await wait(100);assert.equal(w.focused,third);
   assert.equal(w.retained,1);w.clear();await wait(100);assert.equal(w.retained,0);
   const batch=Array.from({length:48},(_,i)=>w.add('Batch '+i));
   assert.equal(w.waiting,46);
   w.remove(stale);w.remove(pinned);
   for(let i=1;i<batch.length;i++){
    assert.deepEqual(events.findLast(([,s])=>s==='visible'),[batch[i],'visible']);
    w.remove(batch[i]);
    const started=Date.now();
    while(i+1<batch.length&&w.showing<2&&Date.now()-started<1500)await wait(10);
   }
   await wait(250);
   assert.equal(w.retained,1);assert.equal(w.showing,1);assert.equal(w.waiting,0);
   w.update(batch[0],'Still pinned');assert.equal(speech.at(-1),'Still pinned');
   for(let i=0;i<32;i++)w.add('Old '+i);
   w.clear();
   const fresh=w.add('Fresh');
   await wait(450);
   assert.equal(w.retained,1);assert.equal(w.showing,1);
   w.update(fresh,'New');assert.equal(speech.at(-1),'New');
   w.hide();
   fs.appendFileSync(log,'Promotion, compaction and redispatch passed\n');
  }
 }catch(e){fs.appendFileSync(log,String(e.stack));throw e}finally{slint.quitEventLoop()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
