const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/portal');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'portal.jsx')],loader:{".svg":"base64"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 const p=await browser.newPage({viewport:{width:560,height:300},reducedMotion:'reduce'});
 await p.setContent('<!doctype html><body style="margin:0;background:#f5f5f5"><div id="root"></div>');
 await p.addScriptTag({content:code});
 for(const scheme of Array.from({length:9},(_,i)=>i))for(const reverse of [false,true]){
  const id=tests.length,c={scheme,reverse},steps=[];
  await p.mouse.move(1,1);await p.evaluate(o=>show(o),{id,...c});
  await p.waitForFunction(()=>document.querySelectorAll('[data-panel]').length===3);
  await p.waitForTimeout(100);
  await p.screenshot({path:path.join(dir,id+'.png')});
  const boxes=await p.evaluate(()=>['Window','Provider','Close'].map(label=>{
    const el=document.querySelector('[data-panel='+label+']'),r=el.getBoundingClientRect();
    const m=el.parentElement;
    return [r.x,r.y,r.width,r.height,m.hasAttribute('data-portal-node')?m.parentElement.id||'body':m.id];
  }));
  assert.deepEqual(boxes.map(b=>b[4]),['body','host','other']);
  for(const [x,y] of [[104,160],[280,160],[456,160],[104,160],[104,52],[280,160]]){
    await p.mouse.click(x,y);await p.waitForTimeout(35);
    steps.push({x,y,...await p.evaluate(()=>({clicks:window.clicks,expanded:document.querySelectorAll('[data-panel]').length===3,restored:document.activeElement.tagName==='BUTTON'&&document.activeElement.innerText==='Toggle panels'}))});
  }
  fs.writeFileSync(path.join(dir,id+'.json'),JSON.stringify(c));
  tests.push({...c,id,boxes,steps});
 }
 const traces=[];
 for(const [open,rows,hidden,columns] of [
  [true,[7,3,5],3,2],[true,[7,3,5],7,3],[true,[5,7],-1,1],
  [true,[],-1,3],[false,[9,4],-1,2],[true,[9,4],-1,2],[true,[4,9],-1,0],
  [true,[4,9,6],-1,3]
 ]){
  const props={open,rows,hidden,columns};
  await p.evaluate(o=>showRows(o),props);
  const count=open?rows.filter(id=>id!==hidden).length*columns:0;
  await p.waitForFunction(n=>document.querySelectorAll('button').length===n,count);
  await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
  const steps=[];
  for(const y of [24,56,88])for(const x of [36,76,116]){
   await p.mouse.click(x,y);
   steps.push({x,y,hits:await p.evaluate(()=>window.hits.splice(0))});
  }
  assert.equal(steps.flatMap(s=>s.hits).length,count);
  traces.push({props,steps});
 }
 fs.writeFileSync(path.join(dir,'rows.json'),JSON.stringify(traces));
 // Record unkeyed Provider behavior separately from the keyed remount contract.
 const switches=[],unkeyed=[];
 for(const [provided,keyed] of [[false,true],[true,true],[true,false]]){
  for(const mode of [0,0,2,1,1,3,0,-1,1,0,-1,3]){
   const props={provided,mode,keyed,open:mode>=0};
   await p.evaluate(o=>moveLayer(o),props);
   await p.waitForFunction(open=>!!document.querySelector('[data-counter]')===open,props.open,{timeout:3000});
   await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done))));
   const steps=[];
   for(const x of [20,100,180,20,100,180]){
    await p.mouse.click(x,16);
    steps.push({x,hits:await p.evaluate(()=>window.hits.splice(0))});
   }
   const bounds=await p.evaluate(()=>[...document.querySelectorAll('[data-counter]')].map(el=>el.getBoundingClientRect().x));
   if(!keyed){
    unkeyed.push({props,steps,bounds});
    continue;
   }
   assert.deepEqual(bounds,props.open?[mode===3?4:mode===1?164:84]:[]);
   assert.equal(steps.flatMap(s=>s.hits).length,props.open?2:0);
   switches.push({props,steps,bounds});
  }
 }
 fs.writeFileSync(path.join(dir,'unkeyed-provider.json'),JSON.stringify(unkeyed));
 fs.writeFileSync(path.join(dir,'switches.json'),JSON.stringify(switches));
 const clicks=[];
 for(const kind of ['Button','ToggleButton','CompoundButton','MenuButton','SplitAction','SplitMenu','TouchArea','TouchPassive','LinkButton','LinkAnchor','LinkSpan'])
 for(const stop of ['none','outer-capture','inner-capture','target','inner-bubble','outer-bubble','disabled',...(!kind.startsWith('Touch')?['focusable','both']:[])]){
  const props={kind,stop,disabled:stop==='disabled'||stop==='both',id:clicks.length};
  await p.evaluate(o=>clickPath(o),props);
  await p.waitForFunction(id=>document.querySelector('#action')?.dataset.case===String(id),props.id);
  const steps=[];
  for(const input of ['focusable','both'].includes(stop)?
   ['cancel','mouse','Enter-down','Enter-down','Enter-up','Space-down','Space-down','Space-up']:
   stop==='disabled'?['mouse']:kind.startsWith('Touch')?['cancel','mouse','mouse']:['cancel','mouse','Enter','Space']){
   const x=kind==='SplitMenu'?228:158;
   if(input==='cancel'){
    await p.mouse.move(x,16);await p.mouse.down();
    await p.mouse.move(300,90);await p.mouse.up();
   }else if(input==='mouse')await p.mouse.click(x,16);
   else if(input.includes('-')){
    const [key,phase]=input.split('-');
    await p.keyboard[phase](key);
   }else await p.keyboard.press(input);
   steps.push({input,events:await p.evaluate(()=>window.pathEvents.splice(0))});
  }
  clicks.push({props,steps});
 }
 fs.writeFileSync(path.join(dir,'clicks.json'),JSON.stringify(clicks));
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests,null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
