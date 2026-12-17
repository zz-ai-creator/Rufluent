const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/dialog-motion');
fs.mkdirSync(dir,{recursive:true});
async function reference(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-v9.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const results=[];
 try{
 for(const mode of ['modal','alert','non-modal'])for(const enter of [true,false]){
 const p=await browser.newPage({viewport:{width:760,height:420},reducedMotion:'no-preference'});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});
 await p.evaluate(({mode,enter})=>{window.opts={mode,controlled:true,external:!enter};show(opts)},{mode,enter});
 await p.waitForTimeout(310);
 await p.evaluate(enter=>update({...opts,external:enter}),enter);
 await p.waitForTimeout(55);
 const data=await p.evaluate(enter=>{
 const surface=document.querySelector('.fui-DialogSurface');
 const tracks=()=>document.getAnimations().filter(a=>a.effect.target===surface||a.effect.target.className.includes('backdrop'));
 const before=tracks();
 function read(){
 const css=getComputedStyle(surface),backdrop=document.querySelector('.fui-DialogSurface__backdrop');
 return [parseFloat(css.scale)||1,+css.opacity,backdrop?+getComputedStyle(backdrop).opacity:null];
 }
 for(const a of before)a.currentTime=135;
 const initial=read();
 update({...opts,external:!enter});
 const after=tracks();
 const same=after.map(a=>before.includes(a));
 const start=read();
 return {initial,start,same,tracks:after.map(a=>[a.currentTime,a.playbackRate,a.effect.getTiming().easing])};
 },enter);

 results.push({mode,enter,...data});await p.close();
 }
 fs.writeFileSync(path.join(dir,'reverse.json'),JSON.stringify(results,null,2));
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/dialog-v9.slint');
 const source=vmUtf8.read(file).replace('private property <int> escape-target;', 'out property <int> escape-target;')+`
 export component ReverseProbe inherits Window {
    in-out property <bool> dialog-open;
    out property <string> escape: Key.Escape;
    out property <int> retained: dialog.escape-target;
    dialog := RFluentDialog {
        open: root.dialog-open; primary: "Save"; secondary: "Cancel"; heading: "Title";
        request-close(reason) => { root.dialog-open = false; }
    }
    in property <bool> opening;
    in property <float> ms: -1;
    out property <float> zoom: motion.zoom;
    out property <float> alpha: motion.surface-alpha;
    out property <float> fade: motion.backdrop-alpha;
    out property <bool> running: motion.running;
    motion := RDialogMotion { open: root.opening; sample-time: root.ms*1ms; }
 }`;
 const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).ReverseProbe;
 const refs=vmUtf8.json(path.join(dir,'reverse.json')),wait=ms=>new Promise(r=>setTimeout(r,ms));
 assert.equal(refs.length,6);
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
 for(const c of refs){
  assert.equal(c.tracks.length,c.mode==='non-modal'?2:3);
  assert.ok(c.same.every(v=>!v));
  const ui=new Probe({opening:c.enter,ms:135});
  for(const values of [c.initial,c.start]){
   const actual=[ui.zoom,ui.alpha,ui.fade];
   values.forEach((v,i)=>{if(v!==null)assert.ok(Math.abs(actual[i]-v)<0.001)});
   ui.opening=!c.enter;ui.ms=0;
  }
 }
 const live=new Probe({});
 live.window.dispatchEvent({type:'window-active-changed',active:true});
 live.dialog_open=true;await wait(310);
 live.window.dispatchEvent({type:'key-pressed',text:live.escape});
 await wait(50);assert.equal(live.dialog_open,false);assert.equal(live.retained,2);
 live.dialog_open=true;await wait(50);assert.equal(live.retained,0);
 for(const enter of [true,false]){
  const ui=new Probe({opening:!enter});
  await wait(310);ui.opening=enter;
  await wait(155);assert.ok(ui.running);
  ui.opening=!enter;await wait(150);
  console.log({enter,running:ui.running,alpha:ui.alpha});
  assert.ok(ui.running&&ui.alpha>0&&ui.alpha<1);
  await wait(145);assert.equal(ui.running,false);assert.equal(ui.alpha,+!enter);
 }
 }finally{slint.quitEventLoop()}
}
(async()=>{if(!process.argv.includes('--replay'))await reference();await native()})().catch(e=>{console.error(e);process.exitCode=1});
