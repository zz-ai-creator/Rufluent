const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const buttons=process.argv.includes('--buttons');
const fixture=buttons?'button-activation':'link-focus';
const kinds=buttons?['button','compound','toggle','checked','controlled','prevent']:['button','anchor','a','span'];
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,fixture+'.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function main(){
 const Probe=slint.loadFile(path.join(__dirname,fixture+'.slint'),{style:'fluent',quiet:true}).Probe;
 const browser=await chromium.launch({channel:'chrome'});
 const errors=[],cases=[];
 let total=0;
 try{
 for(const pointerFirst of (buttons?[false,true]:[false]))for(const kind of kinds)for(const disabled of [false,true])for(const reachable of [false,true]){
  const p=await browser.newPage();
  await p.setContent('<!doctype html><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  const config={kind,disabled,reachable};
  await p.evaluate(cfg=>show(cfg),config);
  await p.waitForSelector(buttons?'#subject':'.fui-Link');
  const steps=[],trace=[],events=[];
  cases.push({...config,steps,trace});
  const ui=new Probe(config);
  ui.record=v=>events.push(v);
  const send=e=>ui.window.dispatchEvent(e);
  send({type:'window-active-changed',active:true});
  const keys={Tab:ui.tab,Enter:ui.enter,Space:ui.space,Escape:ui.escape};
  async function step(type,key,x=35,y=30){
   let event;
   if(type.startsWith('pointer')){
    const position={x,y};
    if(type==='pointer-moved')await p.mouse.move(position.x,position.y);
    else if(type==='pointer-pressed')await p.mouse.down();
    else await p.mouse.up();
    event={type,position,button:'left'};
   }else{
    if(type==='key-pressed')await p.keyboard.down(key);
    else await p.keyboard.up(key);
    event={type,text:keys[key]??key};
   }
   steps.push(event);
   send(event);
   await p.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>done())));
   const expected=await p.evaluate(()=>read());
   trace.push(expected);
   const actual=[ui.focused,ui.ring,ui.pressed,events.slice()];
   if(buttons)actual.push(ui.checked,ui.down);
   total++;
   if(JSON.stringify(actual)!==JSON.stringify(expected))errors.push([kind,disabled,reachable,steps.length,key||type,actual,expected]);
  }
  async function press(key){await step('key-pressed',key);await step('key-released',key)}
  if(pointerFirst){
   await step('pointer-moved');await step('pointer-pressed');
   await step('pointer-moved',null,170);await step('pointer-released',null,170);
   await p.evaluate(()=>getSelection().removeAllRanges());
   await press('Enter');await press('Space');
  }else for(const key of ['Tab','Enter','Space'])await press(key);
  for(const type of ['pointer-moved','pointer-pressed','pointer-released'])await step(type);
  for(const key of ['r','Escape','Space','Enter'])await press(key);
  for(const key of ['Enter','Space']){
   await step('key-pressed',key);await step('key-pressed',key);await step('key-released',key);
  }
  await press('Enter');
  await step('pointer-pressed');
  await step('pointer-moved',null,170);
  await step('pointer-released',null,170);
  // Start the next gesture on unselected text. Browser selection drag is a separate operation.
  await p.evaluate(()=>getSelection().removeAllRanges());
  await step('pointer-moved');
  await step('pointer-pressed');
  await step('pointer-moved',null,170);
  await step('pointer-moved');
  await step('pointer-released');
  if(kind==='anchor'&&!disabled&&!reachable){
   for(const [dx,dy] of [[1,0],[2,0],[3,0],[4,0],[5,0],[8,0],[20,0],[0,3],[0,4],[-4,0],[0,-4],[3,3]]){
    await step('pointer-pressed');
    await step('pointer-moved',null,35+dx,30+dy);
    await step('pointer-released',null,35+dx,30+dy);
    await step('pointer-moved');
   }
  }
  await step('key-pressed','Space');await press('Escape');await step('key-released','Space');
  await step('key-pressed','Space');await press('Tab');await step('key-released','Space');
  await p.close();
 }
 }finally{await browser.close()}
 console.log(total,'snapshots',errors.length,'differences',JSON.stringify(errors.slice(0,6)));
 assert.equal(total,buttons?2016:704);
 assert.equal(errors.length,0);
 if(process.argv.includes('--native'))require('./compiled-form.cjs')(fixture,cases);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
main().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
