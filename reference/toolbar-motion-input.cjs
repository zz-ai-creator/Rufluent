const path=require('node:path'),utf8=require('../tools/utf8.cjs'),fs=require('node:fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/toolbar-stack');
const file=path.resolve(__dirname,'../base/toolbar.slint');
const source=utf8.read(file).replaceAll('\r\n','\n').replace('    Rectangle {\n        width: root.glyph;', '    glyph-box := Rectangle {\n        width: root.glyph;')
 .replace('private property <color> tint:', 'out property <color> tint:')
 .replace('    callback invoke();', '    out property <color> face: surface; out property <color> label-ink: ink; out property <color> glyph-ink: glyph-box.tint; callback invoke();')+`
export component MotionProbe inherits Window {
 width: 160px; height: 100px;
 in property <int> scheme;
 in property <bool> reduce;
 out property <float> tick: animation-tick()/1ms;
 out property <color> face: b.face;
 out property <color> ink: b.label-ink;
 out property <color> tint: b.glyph-ink;
 b := RToolbarButton {
  x:20px;y:20px;theme-index:root.scheme;reduced-motion:root.reduce;
  item:{text:"Save",stacked:true,icon:@image-url("../icons/fluent/Save20Regular.svg")};
 }
}`;
const reverse=process.argv.includes('--reverse');
const sampled=source.replace('out property <color> face: surface;', 'in property <duration> clock; out property <color> face: surface;')
 .replaceAll('reduced: root.reduced-motion;', 'reduced: root.reduced-motion; sample-time: root.clock;')
 .replace(' in property <bool> reduce;', ' in property <bool> reduce; in property <int> ms;')
 .replace('x:20px;y:20px;theme-index:', 'x:20px;y:20px;clock:root.ms*1ms;theme-index:');
const automatic=process.argv.includes('--automatic');
const appearances=process.argv.includes('--appearance');
const variant=sampled.replace(' in property <int> scheme;', ' in property <int> scheme; in property <ToolItem> data; in property <bool> automatic; out property <bool> selected: b.checked;')
 .replace(/^  item:.*;/m,'  item:root.data; grouped:!root.automatic;');
const Probe=slint.loadSource(appearances?variant:reverse?sampled:source,file,{style:'fluent',quiet:true}).MotionProbe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function cssColors(ref){
 return [ref.fill,ref.ink,ref.tint].map(s=>{
  const [r,g,b,a=1]=s.match(/[\d.]+/g).map(Number);
  return [r,g,b,Math.round(a*255)];
 });
}
function measure(actual,ref){
 const css=cssColors(ref);
 const delta=actual.map((rgba,i)=>Math.max(...rgba.map((v,j)=>Math.abs(v-css[i][j])*(j===3?1:Math.max(rgba[3],css[i][3])/255))));
 return {css,delta,max:Math.max(...delta)};
}
function read(ui){
 return [ui.face.color,ui.ink.color,ui.tint.color].map(c=>[c.red,c.green,c.blue,c.alpha]);
}
async function verifyAppearances(){
 const tests=utf8.json(path.join(dir,automatic?'automatic-motion.json':'appearance-motion.json'));
 const errors=[],seen=new Set();
 let total=0,peak=0;
 for(const {scheme,appearance,kind,checked,reduce,steps} of tests){
  seen.add([scheme,appearance,kind,checked,reduce].join('/'));
  const ui=new Probe({scheme,reduce,automatic,ms:0,data:{appearance,kind:['command','toggle','radio'][kind],
    checked,text:'Save',icon_path:'M0 0H20V20H0Z'}});
  const send=(type,out)=>ui.window.dispatchEvent({type,button:'left',position:out?{x:1,y:1}:{x:32,y:32}});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  send('pointer-moved',true);
  await wait(20);
  assert.deepEqual(steps.map(s=>s.op),['hover','press','release','leave']);
  for(const [j,{op,samples}] of steps.entries()){
   const start=200*(j+1);
   ui.ms=start;
   read(ui);
   send(['pointer-moved','pointer-pressed','pointer-released','pointer-moved'][j],j===3);
   await wait(18);
   if(kind){
    const expected=automatic&&j>=2?(kind===2||!checked):checked;
    assert.equal(steps[j].selected,String(expected),JSON.stringify({scheme,appearance,kind,checked,op}));
    assert.equal(ui.selected,expected);
   }
   assert.equal(samples.length,reduce?2:101);
   for(const [k,ref] of samples.entries()){
    assert.equal(ref.ms,reduce?[1,100][k]:k);
    ui.ms=start+ref.ms;
    const actual=read(ui),r=measure(actual,ref);
    total++;peak=Math.max(peak,r.max);
    if(r.max>1)errors.push({scheme,appearance,kind,checked,reduce,op,ms:ref.ms,actual,...r});
   }
  }
  ui.hide();
 }
 fs.writeFileSync(path.join(dir,automatic?'automatic-motion-result.json':'appearance-motion-result.json'),JSON.stringify({total,peak,errors}));
 console.log(seen.size,'cases',total,'samples',errors.length,'outliers',peak,'peak');
 assert.equal(seen.size,automatic?216:270);assert.equal(total,automatic?44496:55620);assert.equal(errors.length,0);
}
async function verifyReverse(){
 const tests=utf8.json(path.join(dir,'reverse.json')),rows=[];
 assert.equal(new Set(tests.map(c=>[c.scheme,c.press,c.at].join())).size,54);
 for(const {scheme,press,at,samples,props,before} of tests){
  assert.deepEqual(before,[samples[0].fill,samples[0].ink]);
  assert.equal(samples.length,101);
  const track=props.find(([name])=>name==='background-color');
  if(samples[0].fill!==samples.at(-1).fill)assert(track&&track[1]>0&&track[1]<100);
  const ui=new Probe({scheme,ms:0});
  const send=(type,out=false)=>ui.window.dispatchEvent({type,button:'left',position:out?{x:1,y:1}:{x:68,y:45}});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  send('pointer-moved',true);
  await wait(30);
  ui.ms=200;
  send('pointer-moved');
  await wait(24);
  if(press){ui.ms=400;send('pointer-pressed');await wait(24)}
  const start=(press?400:200)+at;
  ui.ms=start;
  send(press?'pointer-released':'pointer-moved',!press);
  await wait(24);
  for(const ref of samples){
   ui.ms=start+ref.ms;
   const actual=read(ui),result=measure(actual,ref);
   rows.push({scheme,press,at,ms:ref.ms,actual,...result});
  }
  ui.hide();
 }
 const bad=rows.filter(r=>r.max>1);
 fs.writeFileSync(path.join(dir,'reverse-result.json'),JSON.stringify(rows),'utf8');
 console.log(tests.length,'reversals',rows.length,'samples',bad.length,'outliers',Math.max(...rows.map(r=>r.max)),JSON.stringify(bad.slice(0,2)));
 assert.equal(tests.length,54);assert.equal(rows.length,5454);assert.equal(bad.length,0);
}
async function run(){
 const tests=utf8.json(path.join(dir,'motion.json')),rows=[];
 for(const {scheme,reduce,steps} of tests){
  const ui=new Probe({scheme,reduce});
  const send=(type,out=false)=>ui.window.dispatchEvent({type,button:'left',position:out?{x:1,y:1}:{x:68,y:45}});
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  send('pointer-moved',true);
  await wait(120);
  for(const {op,samples} of steps){
   void ui.face;void ui.ink;void ui.tint;
   send(({hover:'pointer-moved',press:'pointer-pressed',release:'pointer-released',leave:'pointer-moved'})[op],op==='leave');
   const start=ui.tick;
   for(let i=0;i<14;i++){
    const ms=Math.round(ui.tick-start);
    const ref=samples[reduce?0:Math.min(100,ms)];
    const actual=read(ui);
    const raw=measure(actual,ref);
    rows.push({scheme,reduce,op,ms,actual,raw,error:raw.max});
    if(ms>=110)break;
    await wait(10);
   }
  }
  ui.hide();
  if(process.argv.includes('--quick'))break;
 }
 fs.writeFileSync(path.join(dir,'motion-result.json'),JSON.stringify(rows,null,2),'utf8');
 const bad=rows.filter(r=>r.error>1);
 console.log(rows.length,'samples',bad.length,'outliers',Math.max(...rows.map(r=>r.error)),bad.slice(0,2));
 assert.equal(tests.length,18);
 for(const test of tests){
  if(process.argv.includes('--quick')&&test!==tests[0])continue;
  for(const step of test.steps){
   const group=rows.filter(r=>r.scheme===test.scheme&&r.reduce===test.reduce&&r.op===step.op);
   assert(group.some(r=>r.ms>=100)&&group.some(r=>r.ms>20&&r.ms<80)&&group[0].ms===0);
   if(!test.reduce){
    for(const [name,prop] of [['fill','background-color'],['ink','color']]){
     const changed=step.samples[0][name]!==step.samples.at(-1)[name];
     const track=step.props.find(([property])=>property===prop);
     assert.equal(!!track,changed);
     if(track)assert.equal(track[1],100);
    }
   }
  }
 }
 assert.equal(bad.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
(appearances?verifyAppearances():reverse?verifyReverse():run()).catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
