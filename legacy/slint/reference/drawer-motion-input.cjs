const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/drawer-motion');
const file=path.resolve(__dirname,'../gallery/only-drawer.slint');
const source=`import { RDrawer } from "../base/drawer.slint";
import { DrawerSize } from "../base/inline-drawer.slint";
export component Probe inherits Window {
 width:540px; height:440px;
 in property <int> scheme;
 in property <bool> rtl;
 in property <bool> overlay;
 in property <bool> enter;
 in property <bool> bottom;
 in property <bool> at-end;
 in property <int> scale;
 in property <int> ms;
 in property <bool> reduce;
 out property <float> clock: animation-tick()/1ms;
 out property <float> changed-at;
 changed enter => { changed-at = animation-tick()/1ms; }
 out property <float> left: panel.panel-x/1px;
 out property <float> top: panel.panel-y/1px;
 out property <float> w: panel.panel-width/1px;
 out property <float> h: panel.panel-height/1px;
 out property <float> alpha: panel.panel-progress;
 out property <float> shade: panel.backdrop-progress;
 panel := RDrawer {
  width:root.width;height:root.height;
  theme-index:root.scheme;open:root.enter;overlay:root.overlay;rtl:root.rtl;
  at-end:root.at-end;bottom:root.bottom;sample-time:root.ms*1ms;reduced-motion:root.reduce;
  size:[DrawerSize.small,DrawerSize.medium,DrawerSize.large,DrawerSize.full][root.scale];
 }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const tests=utf8.json(path.join(dir,'tests.json')),rows=[];
assert.equal(new Set(tests.map(t=>[t.overlay,t.size,t.position,t.rtl,t.enter].join())).size,96);
for(const c of tests){
 const {scheme,rtl,overlay,enter,size,position}=c;
 const ui=new Probe({scheme,rtl,overlay,enter,scale:['small','medium','large','full'].indexOf(size),bottom:position==='bottom',at_end:position==='end'});
 for(const s of c.samples){
  ui.ms=s.t;
  const geometry=Math.max(Math.abs(s.x-ui.left),Math.abs(s.y-ui.top),Math.abs(s.width-ui.w),Math.abs(s.height-ui.h));
  const alpha=Math.abs(ui.alpha-s.opacity),shade=Math.abs(ui.shade-(s.backdrop??0));
  rows.push({id:c.id,enter,t:s.t,geometry,alpha,shade,actual:[ui.left,ui.top,ui.alpha,ui.shade],expected:[s.x,s.y,s.opacity,s.backdrop]});
 }
 ui.reduce=true;ui.ms=0;
 assert.equal(ui.alpha,+enter);assert.equal(ui.shade,+(overlay&&enter));
 ui.hide();
}
fs.writeFileSync(path.join(dir,'input.json'),JSON.stringify(rows,null,2),'utf8');
const bad=rows.filter(r=>r.geometry>0.1||r.alpha>0.001||r.shade>0.001);
console.log(rows.length,'frames',bad.length,'errors',...['geometry','alpha','shade'].map(k=>Math.max(...rows.map(r=>r[k]))),bad.slice(0,2));
assert.equal(rows.length,960);assert.equal(bad.length,0);
async function checkLive(){
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const report=[];
 for(let scale=0;scale<4;scale++){
  const duration=tests.find(c=>c.overlay&&c.size===['small','medium','large','full'][scale]).tracks.find(t=>t.target==='panel').duration;
  const ui=new Probe({overlay:true,scale,ms:-1,enter:false});
  const sample=new Probe({overlay:true,scale});
  await wait(50);
  for(const enter of [true,false]){
   void ui.alpha;void ui.shade;
   const start=ui.clock;
   ui.enter=enter;sample.enter=enter;
   let count=0,last=enter?0:1;
   do{
    const elapsed=ui.clock-start,alpha=ui.alpha,shade=ui.shade;
    assert(enter?alpha>=last:alpha<=last);
    last=alpha;
    const errors=[elapsed,Math.max(0,elapsed-1)].map(t=>{
     sample.ms=t;
     return Math.max(Math.abs(alpha-sample.alpha),Math.abs(shade-sample.shade));
    });
    report.push({scale,enter,duration,elapsed,alpha,shade,error:Math.min(...errors)});
    if(elapsed>duration+15)break;
    await wait(14);
   }while(++count<80);
   assert.equal(last,+enter);
   assert(report.some(r=>r.scale===scale&&r.enter===enter&&r.shade>0.3&&r.shade<0.7));
  }
  ui.hide();sample.hide();
 }
 fs.writeFileSync(path.join(dir,'live.json'),JSON.stringify(report,null,2),'utf8');
 const wrong=report.filter(s=>s.error>0.001);
 console.log(report.length,'live samples',wrong.length,'errors',wrong.slice(0,2));
 assert.equal(wrong.length,0);
}
async function checkReverse(){
 const cases=utf8.json(path.join(dir,'reverse.json')),report=[],manual=[];
 assert.equal(new Set(cases.map(c=>[c.overlay,c.size,c.position,c.enter].join())).size,48);
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const read=ui=>[ui.left,ui.top,ui.alpha,ui.shade];
 const distance=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i])/(i<2?0.1:0.001)));
 for(const c of cases){
  const {scheme,rtl,overlay,enter,size,position,at,duration}=c;
  assert.equal(c.info.length,overlay?2:1);
  assert(c.info.every(t=>!t.same&&t.time===0&&t.rate===1&&t.duration===duration));
  const opts={scheme,rtl,overlay,scale:['small','medium','large','full'].indexOf(size),bottom:position==='bottom',at_end:position==='end'};
  const sample=new Probe({...opts,enter,ms:at});
  assert(distance(read(sample),c.initial)<=1);
  sample.enter=!enter;
  for(const s of c.samples){
   sample.ms=s.t;
   manual.push({id:c.id,t:s.t,expected:s.state,actual:read(sample),error:distance(read(sample),s.state)});
  }
  const ui=new Probe({...opts,enter:!enter,ms:-1,reduce:true});
  await wait(35);
  ui.reduce=false;
  ui.enter=enter;
  // Drive the hidden event loop at frame cadence during the first leg too.
  const started=ui.clock;
  do{void ui.alpha;await wait(8)}while(ui.clock-started<at);
  const before=read(ui);
  assert(before[2]>0&&before[2]<1,'not interrupted '+c.id);
  const start=ui.clock;
  ui.enter=!enter;
  const first=read(ui);
  assert(distance(first,c.start)<=1,JSON.stringify({id:c.id,first,start:c.start}));
  let count=0;
  do{
   const delay=count===0?0:ui.changed_at-start;
   assert(delay>=0&&delay<=16,JSON.stringify({id:c.id,delay}));
   const elapsed=ui.clock-start-delay,actual=read(ui);
   sample.ms=elapsed;
   const expected=read(sample);
   report.push({id:c.id,delay,elapsed,actual,expected,error:distance(actual,expected)});
   if(elapsed>duration+20)break;
   await wait(18);
  }while(++count<60);
  assert.equal(ui.alpha,+!enter);
  assert(report.some(r=>r.id===c.id&&r.elapsed>duration*.75&&r.elapsed<duration&&r.actual[2]>0&&r.actual[2]<1));
  ui.hide();sample.hide();
 }
 fs.writeFileSync(path.join(dir,'reverse-result.json'),JSON.stringify({manual,report}),'utf8');
 const bad=[...manual,...report].filter(r=>r.error>1);
 console.log(manual.length,'React comparisons',report.length,'live reversal samples',bad.length,'errors',bad.slice(0,2));
 assert.equal(manual.length,288);assert.equal(bad.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
checkLive().then(()=>process.argv.includes('--reverse')?checkReverse():undefined).catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
