const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const traversal=process.argv.includes('--traversal');
const themeArg=process.argv.find(a=>a.startsWith('--theme='));
if(themeArg)assert(traversal&&/^--theme=[0-8]$/.test(themeArg),'Use --traversal --theme=0 through --theme=8');
const theme=themeArg?Number(themeArg.slice(8)):0;
const settled=process.argv.includes('--settled');
if(settled)assert(traversal,'--settled requires --traversal');
const nonmodal=process.argv.includes('--non-modal'),sample=process.argv.includes('--sample');
if(traversal)assert(!sample&&!nonmodal&&!process.argv.includes('--probe')&&!process.argv.includes('--quick'),
 '--traversal covers all three dialog modes and accepts --theme and --replay');
const dir=path.resolve(__dirname,'../.local/dialog-scroll'+(traversal?'-traversal-'+theme+(settled?'-settled':''):nonmodal?'-nonmodal':'')+(sample?'-sample':''));
fs.mkdirSync(dir,{recursive:true});
async function reference(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'dialog-fit.jsx')],write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 const tests=[];
 try{
 const p=await browser.newPage();
 for(const mode of traversal?['modal','alert','non-modal']:[nonmodal?'non-modal':'modal'])
 for(let scheme=traversal?theme:0;scheme<(traversal?theme+1:9);scheme++)for(const rtl of [false,true])for(const [width,height] of [[400,420],[680,280],[400,300],[680,360]]){
  const c={scheme,rtl,width,height,long:true,start:width>480,mode,steps:[]};
  if(sample&&(rtl||![0,7].includes(scheme)))continue;
  if(process.argv.includes('--probe')&&!(scheme>=7&&height===280))continue;
  await p.setViewportSize({width,height});
  await p.goto('about:blank');
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  await p.evaluate(o=>show(o),c);
  await p.mouse.click(64,32);await p.mouse.move(width/2,110);
  const sequence=mode==='non-modal'?['open','Tab','Tab','Shift+Tab','Shift+Tab']:
   ['open','Shift+Tab','Shift+Tab','Tab','Tab'];
  for(const op of traversal?sequence:nonmodal?['open',96,'End','Home','Tab','End','Home','Tab','Shift+Tab','Shift+Tab','Shift+Tab']:['open','Home',96,2000,-64,'End','Home',-2000,'Tab']){
   if(typeof op==='number')await p.mouse.wheel(0,op);
   else if(op!=='open')await p.keyboard.press(op);
   await p.waitForTimeout(traversal?(op==='open'?350:settled?500:60):op==='open'?300:typeof op==='number'?85:nonmodal?180:op==='Tab'?500:240);
   const state=await p.evaluate(()=>[...['Surface','Content'].map(n=>document.querySelector('.fui-Dialog'+n).scrollTop),document.activeElement.tagName==='BUTTON'?document.activeElement.ariaLabel||document.activeElement.innerText:document.activeElement.classList.contains('fui-DialogContent')?'content':document.activeElement.tagName]);
   if(op==='Tab'&&process.argv.includes('--probe')){
    await p.waitForTimeout(450);
    console.log(scheme,rtl,state,await p.evaluate(()=>{const el=document.querySelector('.fui-DialogSurface');return [el.scrollTop,el.scrollHeight-el.clientHeight,...[...el.querySelectorAll('button')].map(b=>b.getBoundingClientRect().height)]}));
   }
   c.steps.push({op,state});
  }
  tests.push(c);
  if(!process.argv.includes('--probe'))fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests));
 }
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-dialog-fit.slint');
 const source=vmUtf8.read(file).replace('inherits Window {',`inherits Window {
  out property <float> outer: dialog.scroll-offset / 1px;
  out property <float> inner: dialog.content-offset / 1px;
  out property <string> target: trigger.focused ? "Open" : dialog.content-focused ? "content" : dialog.focus-name;
  out property <string> kBacktab: Key.Backtab;
  out property <string> kShift: Key.Shift;
  out property <string> kHome: Key.Home;
  out property <string> kEnd: Key.End;
  out property <string> kTab: Key.Tab;`);
 const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Demo;
 const tests=vmUtf8.json(path.join(dir,'tests.json')),results=[];
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 if(traversal){
  const cases=new Set();
  for(const c of tests){
   assert.equal(c.scheme,theme);
   assert.equal(c.steps.length,5);
   cases.add([c.mode,c.rtl,c.width,c.height].join('/'));
  }
  assert.equal(cases.size,24);
 }
 const quick=process.argv.includes('--quick');
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
 for(const backtab of traversal?[false,true]:[false])for(const [i,c] of tests.entries()){
  if(quick&&i>=4&&i<56)continue;
  const ui=new Probe({mode:['modal','alert','non-modal'].indexOf(c.mode),scheme:c.scheme,rtl:c.rtl,frame_width:c.width,frame_height:c.height,start:c.start,
   copy:Array.from({length:24},(_,j)=>'Review item '+(j+1)).join('\n')});
  const send=e=>ui.window.dispatchEvent(e),position={x:c.width/2,y:110};
  send({type:'window-active-changed',active:true});
  for(const {op,state} of c.steps){
   if(op==='open'){
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:64,y:32},button:'left'});
    send({type:'pointer-moved',position});
   }else if(typeof op==='number')send({type:'pointer-scrolled',position,deltaX:0,deltaY:-op});
   else {
    const keys=(backtab&&op==='Shift+Tab'?'Backtab':op).split('+').map(k=>ui['k'+k]);
    for(const text of keys)send({type:'key-pressed',text});
    for(const text of keys.reverse())send({type:'key-released',text});
   }
   await wait(traversal?(op==='open'?180:settled?225:60):op==='open'?65:nonmodal?45:op==='Tab'?500:35);
   results.push({i,backtab,op,state,actual:[ui.outer,ui.inner,ui.target]});
  }
 }
 const errors=results.filter(r=>JSON.stringify(r.state)!==JSON.stringify(r.actual));
 console.log(results.length,'states',errors.length,'errors',errors.slice(0,4));
 fs.writeFileSync(path.join(dir,quick?'quick.json':'results.json'),JSON.stringify(results,null,2));
 if(!quick)assert.equal(results.length,traversal?240:(sample?8:72)*(nonmodal?11:9));
 assert.equal(errors.length,0);
 }finally{slint.quitEventLoop()}
}
(async()=>{if(!process.argv.includes('--replay'))await reference();if(!process.argv.includes('--probe'))await native()})().catch(e=>{console.error(e);process.exitCode=1});
