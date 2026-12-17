const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/text-fields');
fs.mkdirSync(dir,{recursive:true});
const cases=[],drags=[],dimensions=[];
for(const multi of [false,true])for(const field of ['','说明'])for(const required of [false,true])
 for(const state of ['active','disabled','locked'])
 for(const initial of ['', ' ', '夜航 ひかり 안녕 😀',...(multi?['First\nSecond']:[])])
  cases.push({multi,field,required,disabled:state==='disabled',locked:state==='locked',initial});
async function capture(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'text-fields.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:960,height:600}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const size of ['small','medium','large'])for(const cols of [-1,0,1,2,3,4,5,6,7,8,9,10,12,15,20,30,40,80,100,128,256,1000])
   for(const rows of [-1,0,1,2,3,4,8,12,20])dimensions.push({size,cols,rows});
  const intrinsic=await page.evaluate(c=>window.intrinsicAreas(c),dimensions);
  dimensions.forEach((c,i)=>c.expected=intrinsic[i]);
  const tests=[];
  for(let scheme=0;scheme<9;scheme++)for(const rtl of [false,true]){
   await page.evaluate(([s,r])=>window.gallery(s,r),[scheme,rtl]);
   await page.evaluate(()=>document.fonts.ready);
   const boxes=await page.locator('.fui-Textarea').evaluateAll(nodes=>nodes.map(n=>{
    const {x,y,width,height}=n.getBoundingClientRect();
    return [x,y,width,height];
   }));
   assert.equal(boxes.length,30);
   const id=tests.length;
   tests.push({id,scheme,rtl,boxes});
   await page.screenshot({path:path.join(dir,'react-'+id+'.png')});
  }
  fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify(tests),'utf8');
  for(const size of ['small','medium','large'])for(const mode of ['none','horizontal','vertical','both'])for(const rtl of [false,true])
   for(const [dx,dy] of [[40,45],[0,350],[0,-50],[-60,0],[-220,0]]){
    await page.evaluate(args=>window.resizeProbe(...args),[mode,rtl,drags.length,size]);
    const box=page.locator('.fui-Textarea');
    const initial=await box.boundingBox();
    const x=initial.x+(rtl?6:initial.width-6),y=initial.y+initial.height-8;
    await page.mouse.move(x,y);await page.mouse.down();
    await page.mouse.move(x+(rtl?-dx:dx),y+dy,{steps:4});await page.mouse.up();
    const end=await box.boundingBox();
    drags.push({size,mode,rtl,dx,dy,initial,end});
   }
  return await page.evaluate(c=>window.formTrace(c),cases);
 }finally{await browser.close()}
}
function verify(expected){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 for(const multi of [false,true]){
  const tag=multi?'RTextArea':'RInput';
  const Probe=slint.loadSource(`
   import { ${tag} } from "../base/${multi?'inputs':'field'}.slint";
   export component Probe inherits Window {
    in property <string> initial;
    in property <string> field;
    in property <bool> mandatory;
    in property <bool> disabled;
    in property <bool> locked;
    out property <bool> missing:control.value-missing;
    out property <bool> include:control.submits-value;
    out property <string> data:control.value;
    out property <string> key:control.name;
    control := ${tag} { default-value:root.initial; name:root.field; required:root.mandatory; enabled:!root.disabled; read-only:root.locked; }
   }`,path.join(__dirname,'text-probe.slint'),{style:'fluent',quiet:true}).Probe;
  cases.forEach((c,i)=>{
   if(c.multi!==multi)return;
   const ui=new Probe({initial:c.initial,field:c.field,mandatory:c.required,disabled:c.disabled,locked:c.locked});
   assert.deepEqual([ui.data,ui.missing,ui.include?[[ui.key,ui.data]]:[]],expected[i],JSON.stringify(c));
  });
 }
 console.log(cases.length,'React form snapshots matched');
 const Area=slint.loadSource(`
  import { RTextArea,TextAreaSize } from "../base/inputs.slint";
  export component AreaProbe inherits Window {
   in property <TextAreaSize> scale;
   in property <int> cols;
   in property <int> rows;
   area := RTextArea { size:root.scale; cols:root.cols; rows:root.rows; }
   out property <length> w:area.preferred-width;
   out property <length> h:area.height;
  }`,path.join(__dirname,'area-probe.slint'),{style:'fluent',quiet:true}).AreaProbe;
 const area=new Area();
 for(const c of dimensions){
  Object.assign(area,{scale:c.size,cols:c.cols,rows:c.rows});
  assert.deepEqual([area.w,area.h],c.expected,JSON.stringify(c));
 }
 console.log(dimensions.length,'React textarea intrinsic sizes matched');
 const Resize=slint.loadSource(`
  import { RTextArea,TextAreaResize,TextAreaSize } from "../base/inputs.slint";
  export component ResizeProbe inherits Window {
   width:960px; height:600px;
   in property <TextAreaSize> scale;
   in property <bool> controlled;
   out property <length> requested-w:area.width;
   out property <length> requested-h:area.height;
   in property <bool> reverse;
   in property <TextAreaResize> mode;
   out property <length> w:area.width;
   out property <length> h:area.height;
   area := RTextArea { x:300px; y:160px; width:self.preferred-width; size:root.scale;
    resize:root.mode; rtl:root.reverse; controlled-resize:root.controlled;
    resized(w,h)=>{root.requested-w=w; root.requested-h=h;}
   }
  }`,path.join(__dirname,'resize-probe.slint'),{style:'fluent',quiet:true}).ResizeProbe;
 for(const c of drags)for(const controlled of [false,true]){
  const ui=new Resize({controlled,scale:c.size,reverse:c.rtl,mode:c.mode});
  assert.deepEqual([ui.w,ui.h],[c.initial.width,c.initial.height]);
  if(c.dx>0){
   assert.equal(c.end.width-c.initial.width,['horizontal','both'].includes(c.mode)?c.dx:0);
   assert.equal(c.end.height-c.initial.height,['vertical','both'].includes(c.mode)?c.dy:0);
  }
  const x=300+(c.rtl?6:ui.w-6),y=160+ui.h-8;
  const send=(type,t)=>ui.window.dispatchEvent({type,button:'left',position:{x:x+(c.rtl?-c.dx:c.dx)*t,y:y+c.dy*t}});
  send('pointer-moved',0);send('pointer-pressed',0);
  for(let j=1;j<=4;j++)send('pointer-moved',j/4);
  send('pointer-released',1);
  assert.deepEqual([ui.requested_w,ui.requested_h],[c.end.width,c.end.height],JSON.stringify(c));
  const actual=controlled?c.initial:c.end;
  assert.deepEqual([ui.w,ui.h],[actual.width,actual.height],JSON.stringify(c));
 }
 console.log(drags.length,'React resize traces matched');
}
capture().then(verify).catch(e=>{console.error(e);process.exitCode=1});
