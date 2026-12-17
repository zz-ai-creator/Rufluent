const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[];
for(const initial of [undefined,'','locked','夜航 😀','absent'])
 for(const required of [false,true])
 for(const mode of ['active','disabled','all','controlled']){
  if(initial===undefined&&mode==='controlled')continue;
  cases.push({initial,required,controlled:mode==='controlled',disabled:mode==='disabled',all:mode==='all',steps:[1,0,0,2,3,'reset','reset',3,2,'reset',0,2,0]});
 }
for(const rtl of [false,true])for(const initial of [undefined,'夜航 😀'])
 cases.push({rtl,initial,required:true,steps:['Tab','Space:down','Space:up','ArrowRight','ArrowLeft','ArrowDown','ArrowUp','reset','ArrowRight','reset','Space:down','Space:up']});
cases.push({autoName:true,initial:'last',steps:[0,2]});
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'radio-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const [id,c] of cases.entries()){
   await page.evaluate(([c,id])=>window.mount(c,id),[c,id]);
   const read=()=>page.evaluate(()=>window.snapshot());
   c.trace=[await read()];
   for(const step of c.steps){
    if(typeof step==='number')await page.evaluate(i=>window.pick(i),step);
    else if(step==='reset')await page.evaluate(()=>document.querySelector('form').reset());
    else if(step.includes(':'))await page.keyboard[step.split(':')[1]]('Space');
    else await page.keyboard.press(step);
    c.trace.push(await read());
   }
  }
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const keys=['Tab','Space','RightArrow','LeftArrow','DownArrow','UpArrow'].map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
 const source=`
 import { RRadioGroup } from "../base/radio.slint";
 export component Probe inherits Window {
  width: 200px; height: 160px;
  ${keys}
  in property <bool> mandatory;
  in property <bool> disabled;
  in property <bool> all;
  in property <bool> controlled;
  in property <bool> reverse;
  in property <string> initial;
  in property <bool> empty;
  out property <bool> valid: group.valid;
  out property <int> index: group.selected-index;
  out property <bool> include: group.submits-value;
  out property <string> field: group.name;
  out property <string> data: group.value;
  callback record(string);
  out property <int> focus-index: group.focused ? group.index : -1;
  public function reset(){group.reset-form();}
  public function pick(i:int) { group.activate(i); }
  group := RRadioGroup {
   x:0px; y:0px; width:200px; height:128px;
   name:"选项"; rtl:root.reverse; controlled:root.controlled;
   required:root.mandatory; enabled:!root.disabled; default-value:root.initial;
   default-empty-value-selected:root.empty;
   options:[{value:"",label:"Item 0",disabled:root.all},{value:"locked",label:"Item 1",disabled:true},
            {value:"夜航 😀",label:"Item 2",disabled:root.all},{value:"last",label:"Item 3",disabled:root.all}];
   selected(v) => { root.record(v); }
  }
 }`;
 const compile=code=>slint.loadSource(code,path.join(__dirname,'radio-probe.slint'),{style:'fluent',quiet:true}).Probe;
 const Probe=compile(source);
 const Provider=compile(source.replaceAll("RRadioGroup","RRadioGroupProvider"));
 const autoSource=source.replace(/name:"[^"]+";/,'').replace('group := RRadioGroup {','second := RRadioGroup { visible:false; } out property <string> other:second.name; group := RRadioGroup {');
 const Auto=compile(autoSource),AutoProvider=compile(autoSource.replaceAll('RRadioGroup','RRadioGroupProvider'));
 const wait=()=>new Promise(resolve=>setTimeout(resolve,18));
 const failures=[];
 let checks=0;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const View of [Probe,Provider])for(const [id,c] of cases.entries()){
   const ui=new (c.autoName?(View===Probe?Auto:AutoProvider):View)({mandatory:!!c.required,controlled:!!c.controlled,disabled:!!c.disabled,all:!!c.all,reverse:!!c.rtl,initial:c.initial??'',empty:c.initial===''});
   const events=[];
   ui.record=v=>events.push(v);
   const initialName=ui.field;
   const send=e=>ui.window.dispatchEvent(e);
   try{
    if(typeof c.steps[0]==='string'){ui.show();await wait();send({type:'window-active-changed',active:true})}
    for(const [i,step] of [null,...c.steps].entries()){
     if(typeof step==='number')ui.pick(step);
     else if(step==='reset')ui.reset();
     else if(step){
      const text=ui['k'+step.split(':')[0].replace(/^Arrow(.+)$/,'$1Arrow')];
      if(!step.endsWith(':up'))send({type:'key-pressed',text});
      if(!step.endsWith(':down'))send({type:'key-released',text});
     }
     await wait();
     const actual=[ui.valid,ui.index,ui.include?[[ui.field,ui.data]]:[],events.slice(),ui.focus_index];
     if(c.autoName){
      assert.match(ui.field,/^radiogroup-/);
      assert.notEqual(ui.field,ui.other);
      assert.match(c.trace[i][2][0][0],/^radiogroup-/);
      assert.equal(c.trace[i][2][0][0],c.trace[0][2][0][0]);
      assert.equal(ui.field,initialName);
     }
     checks++;
     // DOM .click() does not move focus, unlike native pointer activation.
     const normalize=row=>c.autoName?[row[0],row[1],row[2].map(([,v])=>v),row[3]]:
      typeof c.steps[0]==='number'?row.slice(0,4):row;
     try{assert.deepEqual(normalize(actual),normalize(c.trace[i]))}catch{failures.push({id,step,actual,expected:c.trace[i]})}
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 console.log('RadioGroup',cases.length,'cases',checks,'snapshots',failures.length,'differences');
 assert.equal(failures.length,0,JSON.stringify(failures.slice(0,4)));
}
baseline().then(native).catch(e=>{console.error(e);process.exitCode=1});
