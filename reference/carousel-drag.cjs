const path=require('node:path'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs'),fs=require('node:fs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/carousel-themes');
const file=path.resolve(__dirname,'../gallery/only-carousel.slint');
const live=process.argv.includes('--live');
const source=utf8.read(file).replace('inherits Window {','inherits Window {out property <string> status: root.title; in property <float> stamp;').replace('carousel := RCarousel {','carousel := RCarousel { pointer-time: '+(live?'-1ms':'root.stamp*1ms')+';');
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).CarouselExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const {chromium}=require('playwright-core');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'carousel.jsx')],loader:{".svg":"dataurl"},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const mixed=[60,90,60,116,94,67,92];
const gestures=[
 ['hold',[105],220],['long',[212],220],['flick',[42],0],['tiny',[6],0],
 ['edge',[-92],0],['loop',[-92],0,true],['reverse',[148,54],210],
 ['return',[220,0],0],['pause',[44],220],
 ['two',[173],220,false,80],['three',[244],220,false,80],
 ['back-two',[-170],220,true,80],['back-three',[-242],220,true,80],
 ['fast-end',[185],0,false,80],['reverse-two',[245,168],210,true,80],
 ['mixed',[237],220,false,mixed],['mixed-back',[-165],220,true,mixed],
 ['series',[[165],[80],[-158]],210,false,80],
 ['series-loop',[[-161],[241],[166]],210,true,mixed],
 ['flush-tiny',[6],210,false,80,false],['flush-flick',[42],0,false,80,false],
 ['flush-end',[261],220,false,80,false],['flush-start',[[155],[-250]],210,false,80,false]
];
async function capture(){
 const browser=await chromium.launch({channel:'chrome'});
 try{
 const tests=[];
 for(const rtl of [false,true])for(const [name,steps,hold,circular=false,cardWidth=0,whitespace=!!cardWidth] of gestures){
  const cfg={probe:true,scheme:0,rtl,wide:false,brand:false,play:false,exercise:true,circular,cardWidth,groupSize:cardWidth?1:0,whitespace};
  const p=await browser.newPage({reducedMotion:"reduce",viewport:{width:400,height:220}});
  await p.setContent('<!doctype html><html dir="'+(rtl?"rtl":"ltr")+'"><body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});await p.evaluate(o=>show(o),cfg);
  await p.waitForSelector(".fui-CarouselNavButton");
  await p.waitForFunction(n=>document.querySelectorAll('.fui-CarouselNav button').length===n,cardWidth?7:4);
  await p.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
  await p.waitForTimeout(60);
  const x=rtl?88:312,sign=rtl?1:-1;
  const tracks=Array.isArray(steps[0])?steps:[steps];
  const states=[],timings=[];
  await p.evaluate(()=>{
   window.stamps=[];
   for(const type of ['mousedown','mousemove','mouseup']){
    document.addEventListener(type,e=>{
     if(type==='mousedown')window.stamps=[];
     if(type!=='mousemove'||e.buttons===1)window.stamps.push(e.timeStamp);
    },true);
   }
  });
  for(const track of tracks){
   await p.mouse.move(x,68);await p.mouse.down();
   for(const d of track){await p.waitForTimeout(32);await p.mouse.move(x+sign*d,68)}
   await p.waitForTimeout(hold+10);await p.mouse.up();await p.waitForTimeout(300);
   const times=await p.evaluate(()=>window.stamps.map(t=>t-window.stamps[0]));
   assert.equal(times.length,track.length+2);
   timings.push(times);
   states.push(await p.evaluate(()=>[window.carousel.activeIndex,events.join('-')]));
  }
  const count=await p.locator(".fui-CarouselNav button").count();
  assert.equal(count,cardWidth?7:4);
  tests.push({name,cfg,x,sign,tracks,states,timings,hold});
  await p.close();
 }
 fs.writeFileSync(path.join(dir,'drag.json'),JSON.stringify(tests,null,2),'utf8');
 }finally{await browser.close()}
}
async function run(){
 if(!process.argv.includes('--replay'))await capture();
 const rows=[];
 for(const c of utf8.json(path.join(dir,'drag.json'))){
  const {probe,cardWidth,groupSize,...props}=c.cfg;
  const ui=new Probe({...props,extent:Array.isArray(cardWidth)?0:cardWidth,batch:groupSize});
  if(Array.isArray(cardWidth))ui.widths=new slint.ArrayModel(cardWidth);
  const send=(type,d)=>ui.window.dispatchEvent({type,position:{x:c.x+c.sign*d,y:68},button:'left'});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  await wait(55);
  for(const [i,track] of c.tracks.entries()){
   const times=c.timings[i];
   ui.stamp=times[0];
   send('pointer-moved',0);
   const start=performance.now(),observed=[0];
   async function at(t){
    await wait(Math.max(0,t-(performance.now()-start)));
    observed.push(performance.now()-start);
    ui.stamp=t;
   }
   send('pointer-pressed',0);
   for(const [j,d] of track.entries()){await at(times[j+1]);send('pointer-moved',d)}
   await at(times.at(-1));send('pointer-released',track.at(-1));await wait(c.tracks.length>1?300:45);
   const [,,index,actual]=ui.status.split('/');
   const [page,expected]=c.states[i];
   rows.push({name:c.name,i,times,observed,rtl:props.rtl,expected,page,index,actual});
  }
  ui.hide();
 }
 fs.writeFileSync(path.join(dir,live?'drag-live.json':'drag-result.json'),JSON.stringify(rows,null,2),'utf8');
 const errors=rows.filter(r=>r.expected!==r.actual||Number(r.index)!==r.page);
 console.log(rows.length,'gestures',errors.length,'errors',errors.slice(0,6));
 assert.equal(rows.length,gestures.reduce((n,[,steps])=>n+(Array.isArray(steps[0])?steps.length:1),0)*2);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
