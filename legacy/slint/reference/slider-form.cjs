const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[],keys={ArrowRight:'RightArrow',ArrowLeft:'LeftArrow',ArrowUp:'UpArrow',ArrowDown:'DownArrow',PageUp:'PageUp',PageDown:'PageDown',Home:'Home',End:'End'};
for(const [min,max,step,initial] of [[0,100],[0,100,3,50],[0,1,0.1,0.25],[-1,1,0.1,-0.75],[-0.25,0.8,0.025,0.42],[10,22,5,-5],[10,22,5,30],[2,2,1,2],[0,100,4,26],[0,100,2.5,33],[0,10,0.125,3.25],[-0.1,0.9,0.1,0.15],[0.01,0.99,0.01,0.735],[-100,100,0.2,0.3],[0,1,0.001,0.0005],[0,100,1,50],[1,3,5,3],[0,10,0,8],
 [0,1,0.2,0.7],[-0.3,0.3,0.1,0],[-2.3,1.7,0.2,0.2],[0.1,0.7,0.1,0.3],
 [1,10,0.3,3.55],[0,0.01,0.0001,0.0003],[0,1,0.05,0.575],[0,100,0.01,99.995]])
 for(const state of ['normal','controlled','disabled','anonymous','rtl','vertical','vertical-rtl','accepted']){
  cases.push({min,max,step,initial,state,field:state==='anonymous'?'':'亮度',disabled:state==='disabled',accept:state==='accepted',controlled:['accepted','controlled'].includes(state)&&initial!==undefined,rtl:state.includes('rtl'),vertical:state.includes('vertical')});
 }
for(const [step,initial] of [[1,50],[3,50],[0.1,50],[4,26],[0.01,32.55],[0.001,1.235],[0.0001,33.3333]])
 for(const vertical of [false,true])for(const rtl of [false,true])for(const mode of ['normal','accepted','controlled']){
  cases.push({drag:true,disabled:false,min:0,max:100,step,initial,vertical,rtl,controlled:mode!=='normal',accept:mode==='accepted',field:'亮度',state:'drag-'+mode});
 }
for(const c of cases.slice()){
 if(![3,0.1].includes(c.step)||!['normal','controlled','accepted','drag-normal','drag-controlled','drag-accepted'].includes(c.state))continue;
 for(const slot of ['shared','distinct'])cases.push({...c,slot});
}
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'slider-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   await page.evaluate(args=>window.mount(...args),[c,i]);
   c.trace=[];
   if(c.drag){
    const b=await page.locator('input').boundingBox();
    assert.equal(c.vertical?b.height:b.width,240);
    const ratio=Number((await page.evaluate(()=>window.snapshot()))[0])/100;
    const edge=Math.round((c.vertical||c.rtl?1-ratio:ratio)*224)+14;
    for(const [type,pos] of [['pressed',edge],['moved',edge+1],['moved',9],['moved',17],['moved',36],['moved',73],['moved',98],['moved',103],['moved',92],['moved',148],['moved',204],['moved',121],['moved',122],['moved',179],['moved',250],['moved',-3],['moved',120],['released',120]]){
     await page.mouse.move(b.x+(c.vertical?b.width/2:pos),b.y+(c.vertical?pos:b.height/2));
     if(type==='pressed')await page.mouse.down();
     if(type==='released')await page.mouse.up();
     c.trace.push([type+':'+pos,await page.evaluate(()=>window.snapshot())]);
    }
    continue;
   }
   const update=c.state==='normal'&&!c.slot?['rerender']:[];
   for(const key of [null,...update,...(c.initial===50&&c.step===1?['pointerNear']:[]),...Object.keys(keys),'reset',...update.map(()=>'rerender-min'),'ArrowLeft','PageDown','pointerStart','pointerEnd']){
    if(key?.startsWith('rerender'))await page.evaluate(v=>window.updateDefault(v),key==='rerender'?c.max:c.min);
    else if(key==='reset')await page.evaluate(()=>document.querySelector('form').reset());
    else if(key?.startsWith('pointer')){
     const box=await page.locator('input').boundingBox();
     const t=key==='pointerNear'?0.52:key==='pointerStart'?0.01:0.99;
     await page.mouse.click(box.x+box.width*(c.vertical?0.5:t),box.y+box.height*(c.vertical?t:0.5));
    }else if(key)await page.keyboard.press(key);
    c.trace.push([key,await page.evaluate(()=>window.snapshot())]);
   }
  }
 }finally{await browser.close()}
}
async function verify(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const source=`
  import { RSlider } from "../base/slider.slint";
  export component Probe inherits Window {
   width:240px; height:240px;
   ${Object.entries(keys).map(([k,v])=>'out property <string> k'+k+':Key.'+v+';').join(' ')}
   in property <float> initial;
   in property <float> lower;
   in property <float> upper;
   in property <float> unit;
   in property <string> field;
   in property <bool> disabled;
   in property <bool> controlled;
   in property <bool> accept-value;
   in property <bool> reverse;
   in property <bool> vertical;
   out property <string> data:item.form-value;
   out property <string> name:item.name;
   out property <bool> include:item.submits-value;
   out property <int> count;
   callback record(float,string);
   public function activate(){if !root.disabled {item.focus();}}
   item := RSlider {
    x:0px; y:0px; width:root.vertical ? 32px : 240px; height:root.vertical ? 240px : 32px;
    name:root.field; enabled:!root.disabled; rtl:root.reverse; vertical:root.vertical;
    minimum:root.lower; maximum:root.upper; step:root.unit;
    default-value:root.initial; controlled:root.controlled;
    changed(v) => {root.count+=1; root.record(v,"root"); if root.accept-value { self.value = v; }}
   }
  }`;
 const compile=src=>slint.loadSource(src,path.join(__dirname,'slider-probe.slint'),{style:'fluent',quiet:true}).Probe;
 const Probe=compile(source);
 const Slot=compile(source.replace('    changed(v)',`    input-changed(v) => {root.count+=1; root.record(v,"input"); if root.accept-value { self.value = v; }}
    changed(v)`));
 const failures=[];
 let checks=0;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
 for(const [i,c] of cases.entries()){
  const ui=new (c.slot==='distinct'?Slot:Probe)({accept_value:c.accept,lower:c.min,upper:c.max,unit:c.step??0,initial:c.initial??0,field:c.field,disabled:c.disabled,controlled:c.controlled,reverse:c.rtl,vertical:c.vertical});
  const events=[],sources=[];ui.record=(v,slot)=>{events.push(Math.fround(v));sources.push(slot)};
  ui.window.dispatchEvent({type:'window-active-changed',active:true});ui.activate();
  for(const [key,expected] of c.trace){
   if(c.drag){
    const [action,n]=key.split(':'),pos=Number(n);
    const position={x:c.vertical?16:pos,y:c.vertical?pos:16};
    ui.window.dispatchEvent({type:'pointer-moved',position});
    if(action!=='moved')ui.window.dispatchEvent({type:'pointer-'+action,position,button:'left'});
   }else if(key?.startsWith('pointer')){
    const pos=key==='pointerNear'?125:key==='pointerStart'?2:238;
    for(const type of ['pointer-moved','pointer-pressed','pointer-released'])ui.window.dispatchEvent({type,position:{x:c.vertical?16:pos,y:c.vertical?pos:16},button:'left'});
   }else if(key?.startsWith('rerender')){
    await new Promise(resolve=>setTimeout(resolve,15));
    ui.initial=key==='rerender'?c.max:c.min;
   }else if(key&&key!=='reset')for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui['k'+key]});
   const actual=[ui.data,ui.include?[[ui.name,ui.data]]:[],events.slice()];
   checks++;
   try{
    assert.deepEqual(actual.slice(0,2),expected.slice(0,2));
    assert.deepEqual(sources,expected[3]);
    assert.equal(ui.count,expected[2].length);
    assert.deepEqual(events,expected[2].map(Math.fround));
   }catch{failures.push([i,key,actual,expected])}
  }
 }
 }finally{slint.quitEventLoop()}
 console.log(cases.length,'cases',checks,'snapshots',failures.length,'differences');
 if(failures.length)console.log(failures.slice(0,3).map(f=>JSON.stringify(f)));
 const first=new Map();
 for(const f of failures)if(!first.has(Math.floor(f[0]/8)))first.set(Math.floor(f[0]/8),f);
 assert.equal(failures.length,0,JSON.stringify([...first.values()].map(([i,k,a,b])=>[i,k,a[0],b[0],a[2].length,b[2].length,a[2].at(-1),b[2].at(-1)])));
}
function compiledGrid(){
 // The compiled grid driver does not change slot bindings or remount the control.
 const rows=[];
 const gridCases=cases.filter(c=>!c.slot);
 for(const c of gridCases.filter(c=>c.state==='normal')){
  for(const [key,[expected]] of c.trace)if(key!=='reset'&&!key?.startsWith('rerender'))
   rows.push([[c.min,c.max,c.step??0,key===null?c.initial??0:expected].join(' '),expected]);
 }
 for(const c of gridCases.filter(c=>['normal','rtl','vertical','vertical-rtl'].includes(c.state))){
  let previous=c.initial??0;
  for(const [key,[expected]] of c.trace){
   if(keys[key])rows.push([[c.min,c.max,c.step??0,previous,key,c.vertical,c.rtl].join(' '),expected]);
   previous=expected;
  }
 }
 for(const c of gridCases.filter(c=>c.drag)){
  for(const [action,[expected,,events]] of c.trace){
   rows.push([[c.min,c.max,c.step,c.initial,action,c.vertical,c.rtl,c.controlled,c.accept].join(' '),[expected,...events].join(',')]);
  }
 }
 const exe=path.resolve(__dirname,'../.local/text-cargo/debug/slider-grid.exe');
 const run=require('node:child_process').spawnSync(exe,[],{windowsHide:true,encoding:'utf8',input:rows.map(r=>r[0]).join('\n')+'\n'});
 assert.equal(run.status,0,run.error?.message??run.stderr);
 const actual=run.stdout.trim().split(/\r?\n/);
 assert.equal(actual.length,rows.length);
 const mismatches=rows.flatMap(([input,expected],i)=>actual[i]===expected?[]:[[input,expected,actual[i]]]);
 console.log(rows.length,'compiled grid checks',mismatches.length,'differences');
 assert.equal(mismatches.length,0,JSON.stringify(mismatches.slice(0,8)));
}
baseline().then(verify).then(()=>{if(process.argv.includes('--native'))compiledGrid()}).catch(e=>{console.error(e);process.exitCode=1});
