const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/dialog-motion');
fs.mkdirSync(dir,{recursive:true});
async function reference(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-v9.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const results=[];
 try{
 for(const mode of ['modal','alert','non-modal']){
 const p=await browser.newPage({viewport:{width:760,height:420},reducedMotion:'no-preference'});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(mode=>show({mode}),mode);
 for(const enter of [true,false]){
 if(enter)await p.mouse.click(64,32);else await p.keyboard.press('Escape');
 await p.waitForTimeout(36);
 const data=await p.evaluate(()=>{
 const surface=document.querySelector('.fui-DialogSurface');
 const animations=document.getAnimations().filter(a=>a.effect.target===surface||a.effect.target.className.includes('backdrop'));
 const tracks=animations.map(a=>{a.pause();const {duration,easing}=a.effect.getTiming();return {target:a.effect.target===surface?'surface':'backdrop',duration,easing,frames:a.effect.getKeyframes()}});
 const samples=[];
 for(const t of [0,1,10,20,40,60,80,100,125,150,175,200,225,240,249,250]){
 for(const a of animations)a.currentTime=t;
 const css=getComputedStyle(surface),backdrop=document.querySelector('.fui-DialogSurface__backdrop');
 samples.push({t,scale:parseFloat(css.scale)||new DOMMatrix(css.transform).a,opacity:+css.opacity,backdrop:backdrop?+getComputedStyle(backdrop).opacity:null});
 }
 for(const a of animations)a.finish();
 return {tracks,samples};
 });
 results.push({mode,enter,...data});
 await p.waitForTimeout(60);
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(results,null,2));
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/dialog-v9.slint');
 const source=vmUtf8.read(file).replace('motion := RDialogMotion {',`in property <duration> sample: -1ms;
    out property <float> zoom: surface.transform-scale;
    out property <float> alpha: surface.opacity;
    out property <float> fade: motion.backdrop-alpha;
    motion := RDialogMotion { sample-time: root.sample;`)+`
 export component Probe inherits Window {
    width: 760px; height: 420px;
    in property <bool> show-dialog;
    in property <bool> reduced;
    in property <int> mode;
    in property <float> ms: -1;
    out property <float> zoom: dialog.zoom;
    out property <float> alpha: dialog.alpha;
    out property <float> fade: dialog.fade;
    out property <bool> mounted: provider.mounted;
    out property <bool> interactive: dialog.enabled;
    provider := RDialogProvider { controlled: true; external-open: root.show-dialog; animated: !root.reduced; }
    dialog := RFluentDialog {
      mode: [DialogMode.modal,DialogMode.alert,DialogMode.non-modal][root.mode];
      open: provider.open; animated: provider.animated; sample: root.ms*1ms; heading: "Title"; primary: "Save";
    }
 }`;
 const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
 const results=[],wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
  assert.equal(c.tracks.length,c.mode==='non-modal'?2:3);
  const ui=new Probe({show_dialog:c.enter,mode:['modal','alert','non-modal'].indexOf(c.mode)});
  for(const s of c.samples){
   ui.ms=s.t;
   const delta=Math.max(Math.abs(ui.zoom-s.scale),Math.abs(ui.alpha-s.opacity),s.backdrop===null?0:Math.abs(ui.fade-s.backdrop));
   results.push({mode:c.mode,enter:c.enter,...s,native:[ui.zoom,ui.alpha,ui.fade],delta});
  }
 }
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(results,null,2));
 console.log(results.length,'samples, maximum error',Math.max(...results.map(r=>r.delta)));
 assert.equal(results.length,96);assert.ok(results.every(r=>r.delta<0.001));
 for(const reduced of [false,true]){
  const ui=new Probe({reduced});
  await wait(30);
  for(const open of [true,false]){
   ui.show_dialog=open;await wait(90);
   console.log({reduced,open,alpha:ui.alpha,mounted:ui.mounted});
   assert.equal(ui.interactive,open);
   assert.equal(ui.mounted,open||!reduced);
   if(reduced)assert.equal(ui.alpha,+open);else assert.ok(ui.alpha>0&&ui.alpha<1);
   await wait(220);assert.equal(ui.mounted,open);assert.equal(ui.alpha,+open);
  }
 }
 const gallery=path.resolve(__dirname,'../gallery/only-dialog-v9.slint');
 const Demo=slint.loadSource(vmUtf8.read(gallery),gallery,{style:'fluent',quiet:true}).Demo;
 const demo=new Demo({controlled:true});
 for(const [open,delay,mounted] of [[true,310,true],[false,80,true],[true,270,true],[false,310,false]]){
  demo.external_open=open;
  demo.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
  await wait(delay);
  assert.equal(demo.opened,open);assert.equal(demo.mounted,mounted);
 }
 }finally{slint.quitEventLoop()}
}
(async()=>{if(!process.argv.includes('--replay'))await reference();await native()})().catch(e=>{console.error(e);process.exitCode=1});
