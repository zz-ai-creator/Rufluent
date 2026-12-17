const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[];
for(const initial of [0,1,2.24,2.25,2.5,2.75,5,6])for(const half of [false,true])
 for(const rtl of [false,true])for(const controlled of [false,true])cases.push({initial,half,rtl,controlled,auto:initial===1});
const actions=[null,{defaultOnly:4},'Tab','Space:down','Space:up','ArrowRight','ArrowRight','ArrowLeft','ArrowDown','ArrowUp',0,0,3,3,'ArrowUp','reset',{initial:2},'ArrowDown',{half:true},'ArrowRight',{half:false},{max:2},{max:5},'reset',{half:true},'reset',{initial:1.5},'reset'];
// Remount progressively higher radio inputs, then remove the newest defaults.
for(const half of [false,true])for(const rtl of [false,true]){
 const offset=half?0.5:0;
 const sequence=[null,{max:1}];
 for(const max of [2,3,4,5,9,12]){
  sequence.push({initial:max-offset},{max},'reset');
 }
 sequence.push({max:4},'reset',{max:2},'reset',{initial:6-offset},{max:6},'reset',
  {max:5},'reset',{max:1},'reset',{max:5},'reset',{half:false},'reset',{half:true},'reset');
 cases.push({initial:1-offset,half,rtl,controlled:true,sequence});
}
for(const rtl of [false,true]){
 const sequence=[null,{max:1}];
 for(let max=2;max<=40;max++){
  sequence.push({initial:max%2===0?max:max-0.5},{max});
 }
 // A removed half radio must not regain its old default when enabled again.
 sequence.push('reset',{max:21},'reset',{half:false},'reset',{half:true},'reset',
  {max:19},'reset',{initial:23.5},{max:24},'reset',{max:18},'reset',
  {max:0},'reset',{max:5},'reset',{initial:3.5},{half:false},{half:true},'reset');
 cases.push({initial:1,half:true,rtl,controlled:true,sequence});
}
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'rating-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   const points=await p.evaluate(args=>window.mount(...args),[c,i]);c.trace=[];
   for(const a of c.sequence||actions){
    if(typeof a==='number')await p.mouse.click(...points[a]);
    else if(a==='reset'){
     // Settle hover updates before measuring the synchronous DOM reset.
     await p.mouse.move(600,300);
     await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
     await p.evaluate(()=>document.querySelector('form').reset());
    }
    else if(a&&typeof a==='object')await p.evaluate(v=>window.patch(v),a.defaultOnly?(c.controlled?{}:{initial:a.defaultOnly}):a);
    else if(a?.includes(':'))await p.keyboard[a.split(':')[1]]('Space');
    else if(a)await p.keyboard.press(a);
    c.trace.push(await p.evaluate(()=>window.read()));
   }
  }
 }finally{await browser.close()}
}
async function verify(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const source=`
  import { RRating } from "../base/rating.slint";
  export component Probe inherits Window {
   width:160px; height:48px;
   ${['Tab','Space','UpArrow','DownArrow','LeftArrow','RightArrow'].map(k=>'out property <string> k'+k+':Key.'+k+';').join(' ')}
   in property <float> initial;
   in property <int> limit:5;
   in property <bool> half;
   in property <bool> reverse;
   in property <bool> controlled;
   out property <float> score:stars.checked-value;
   out property <int> pos:stars.focused-index;
   out property <bool> include:stars.submits-value;
   out property <string> field:stars.name;
   out property <string> data:stars.form-value;
   public function reset(){stars.reset-form();}
   public function update(v:float){if root.controlled {stars.value=v;}}
   callback record(float);
   stars := RRating {
    x:0px; y:0px; width:140px; height:28px; name:"评分";
    maximum:root.limit; default-value:root.initial; controlled:root.controlled; rtl:root.reverse; half:root.half;
    selected(v) => {root.record(v);}
   }
  }`;
 const compile=s=>slint.loadSource(s,path.join(__dirname,'rating-probe.slint'),{style:'fluent',quiet:true}).Probe;
 const Probe=compile(source),Auto=compile(source.replace('name:"评分";',''));
 const errors=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const [i,c] of cases.entries()){
   const ui=new (c.auto?Auto:Probe)({initial:c.initial,controlled:c.controlled,reverse:c.rtl,half:c.half});
   const events=[];ui.record=v=>events.push(v);
   const send=e=>ui.window.dispatchEvent(e);
   send({type:'window-active-changed',active:true});
   const field=ui.field;
   await new Promise(resolve=>setTimeout(resolve,12));
   for(const [j,a] of (c.sequence||actions).entries()){
    if(typeof a==='number'){
     const offset=(a+0.5)*(c.half?14:28);
     for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:c.rtl?140-offset:offset,y:14},button:'left'});
    }else if(a==='reset')ui.reset();
    else if(a&&typeof a==='object'){
     if('defaultOnly' in a&&!c.controlled)ui.initial=a.defaultOnly;
     if('initial' in a){ui.initial=a.initial;ui.update(a.initial);}
     if('half' in a)ui.half=a.half;
     if('max' in a)ui.limit=a.max;
    }else if(a&&a!=='reset'){
     const text=ui['k'+a.split(':')[0].replace(/^Arrow(.+)$/,'$1Arrow')];
     if(!a.endsWith(':up'))send({type:'key-pressed',text});
     if(!a.endsWith(':down'))send({type:'key-released',text});
    }
    await new Promise(resolve=>setTimeout(resolve,2));
    const actual=[ui.pos,ui.score,ui.include?[[ui.field,ui.data]]:[],events.slice()];
    const expected=c.trace[j];
    if(c.auto){
     assert.match(field,/^rating-/);assert.equal(field,ui.field);
     for(const row of [actual,expected])for(const pair of row[2]){
      assert.match(pair[0],/^rating-/);pair[0]='rating-';
     }
    }
    try{assert.deepEqual(actual,expected)}catch{errors.push([i,a,actual,expected])}
   }
  }
 }finally{slint.quitEventLoop()}
 console.log(cases.length,'cases',cases.reduce((sum,c)=>sum+c.trace.length,0),'snapshots',errors.length,'differences');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,3)));
}
baseline().then(verify).catch(e=>{console.error(e);process.exitCode=1});
