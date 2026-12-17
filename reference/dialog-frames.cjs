const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dense=process.argv.includes('--dense');
const dir=path.resolve(__dirname,'../.local/dialog-frames'+(dense?'-dense':''));
fs.mkdirSync(dir,{recursive:true});
async function reference(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-v9.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const results=[];
 try{
 for(const mode of ['modal','non-modal']){
 const p=await browser.newPage({viewport:{width:760,height:420},reducedMotion:'no-preference'});
 await p.setContent('<body style="margin:0"><div id="root"></div>');
 await p.addScriptTag({content:code});await p.evaluate(mode=>show({mode}),mode);
 for(const enter of [true,false]){
 if(enter)await p.mouse.click(64,32);else await p.keyboard.press('Escape');
 await p.waitForTimeout(36);
 await p.evaluate(()=>{window.tracks=document.getAnimations().filter(a=>a.effect.target.className.includes('DialogSurface'));for(const a of tracks)a.pause()});
 for(const t of dense?Array.from({length:24},(_,i)=>10*(i+1)):[10,60,125,200,240]){
 const box=await p.evaluate(t=>{
 for(const a of tracks)a.currentTime=t;
 const s=document.querySelector('.fui-DialogSurface');
 const {x,y,width,height}=s.getBoundingClientRect();
 return [x,y,width,height];
 },t);
 const id=results.length;
 results.push({id,t,mode,enter,box});
 await p.screenshot({path:path.join(dir,'react-'+id+'.png')});
 }
 await p.evaluate(()=>tracks.forEach(a=>a.finish()));
 await p.waitForTimeout(75);
 }
 await p.close();
 }
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(results,null,2));
 }finally{await browser.close()}
}
async function run(){
 if(!process.argv.includes('--replay'))await reference();
 const read=name=>vmUtf8.read(path.resolve(__dirname,'..',name));
 const source=read('base/dialog-v9.slint').replace('private property <int> escape-target;', 'private property <int> escape-target: mode == DialogMode.non-modal ? 1 : 2;').replaceAll('"../tokens/','"../../tokens/').replaceAll('"../icons/','"../../icons/').replace('"fluent-buttons.slint"','"../../base/fluent-buttons.slint"').replace('"shadow.slint"','"../../base/shadow.slint"').replace('motion := RDialogMotion {','in property <float> ms; motion := RDialogMotion { sample-time: root.ms*1ms;');
 fs.writeFileSync(path.join(dir,'dialog.slint'),source);
 const page=read('gallery/only-dialog-fit.slint').replaceAll('"../tokens/','"../../tokens/').replace('../base/dialog-v9.slint','dialog.slint').replace('inherits Window {','inherits Window { in property <float> ms;').replace('dialog := RFluentDialog {','dialog := RFluentDialog { ms: root.ms;');
 fs.writeFileSync(path.join(dir,'page.slint'),page);
 const viewer=process.env.SLINT_VIEWER||path.resolve(dir,'../bin/slint-viewer.exe');
 for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
 fs.writeFileSync(path.join(dir,'state.json'),JSON.stringify({ms:c.t,opened:c.enter,mode:c.mode==='modal'?0:2,'frame-width':760,'frame-height':420,copy:'Your changes will be saved to this workspace.'}));
 require('child_process').execFileSync(viewer,['--edition','1.19','--style','fluent','--backend','winit-skia-software','--load-data','state.json','--screenshot','native-'+c.id+'.png','page.slint'],{cwd:dir,windowsHide:true,env:{...process.env,SLINT_SCALE_FACTOR:'1'}});
 }
 require('child_process').execFileSync('python',[path.join(__dirname,'dialog-frames.py'),...(dense?['--dense']:[])],{stdio:'inherit'});
}
run().catch(e=>{console.error(e.message);process.exitCode=1});
