const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const {optionLabel}=require('../host/option-label.cjs');
const model=rows=>rows.map(row=>({...row,label:optionLabel(row.label)}));
const cases=[];
const make=(value,group=0,disabled=false)=>({value,label:value||'请选择',group,disabled});
const items=[make('夜航 😀'),make('locked',0,true),make('archive',2),make('last',1)];
for(const options of [
 [],[make('')],[make('',0,true),...items],[make('',1),...items],[items[0],make(''),...items.slice(1)],
 [items[2],...items],[items[1],items[2]],Array.from({length:20},(_,i)=>make('item'+i,0,i<10))
]){
 for(const initial of [undefined,'','locked','archive','missing','item18'])
 for(const state of ['required','optional','disabled','anonymous']){
  cases.push({options,initial,required:state!=='optional',name:state==='anonymous'?'':'选择',disabled:state==='disabled',steps:[]});
 }
}
for(const initial of [undefined,'','locked','archive','last']){
 cases.push({options:[make(''),...items],initial,required:true,name:'选择',disabled:false,steps:['ArrowDown','End','Home','ArrowUp','ArrowRight','ArrowLeft']});
}
const keyboardCase=(options,steps,initial)=>cases.push({options,steps,initial,required:true,name:'choice',disabled:false});
const letters=[make('Start'),make('Adam',0,true),make('Aardvark',2),make('Alpha'),make('Alpine'),make('Apple'),make('Apricot'),make('Beta'),make('Blue Sky')];
for(const steps of [
 ['a','a','a','a','a'],['a','p','r'],['a','a','p'],['b','l','u','e','Space','s'],
 ['a','x','b'],['a','ArrowDown','b'],['b','b','a'],['a','End','a'],['a','wait','b'],['a','a','a','p'],['b','Home','l'],['b','End','l'],['a','ArrowDown','p'],['a','blur','b'],['a','a','p','wait','b']
])keyboardCase(letters,steps);
keyboardCase([make('Zero'),make('Aloha'),make('Aardvark'),make('Apex')],['a','a','r']);
for(const initial of ['0','9','18']){
 keyboardCase(Array.from({length:21},(_,i)=>make(String(i),0,[3,6,7,10,14,17].includes(i))),
  ['PageDown','PageDown','PageUp','PageUp','Home','PageDown','End','PageUp'],initial);
}
keyboardCase(letters,['a','Home','Space','ArrowDown','Tab']);
keyboardCase(letters,['Shift+Tab','Tab','ArrowDown','Tab','Shift+Tab','End','Shift+Tab']);
const longList=Array.from({length:48},(_,i)=>make(i===39?'Target':i===44?'Torch':'Row '+i,0,i>2&&i<36));
keyboardCase(longList,['t','t','t','wait','r','o']);
keyboardCase(longList,['ArrowDown','ArrowUp','End','Home','PageDown','PageUp'],'Row 2');
for(const initial of ['','locked','archive','last','missing','夜航 😀']){
 const options=[make(''),...items];
 cases.push({options,initial,controlled:true,required:true,name:'choice',disabled:false,steps:[
  'ArrowDown','End',{options:[...options].reverse()},{options:options.filter(o=>o.value!==initial)},
  {options:[]},{options:longList},{initial:'Target'},{initial:'Torch'},'Home',
  {options:[make('Torch'),make('Torch'),make('Target')]},{initial:'Target'},
  {options},{initial:''},'ArrowDown',{initial:'last'}
 ]});
}
for(const initial of [undefined,'b','missing']){
 const options=['a','b','c'].map(s=>make(s));
 for(const empty of [true,false])cases.push({options:empty?[]:options,initial,required:true,name:'choice',disabled:false,steps:[
  {options},{options:[...options].reverse()},'End',{options:options.slice(0,2)},{options:[]},
  {options:[make('x',0,true),make('b'),make('c')]},{options},{initial:'c'},'ArrowDown'
 ]});
}
for(const controlled of [false,true])for(const initial of [undefined,'','locked','archive','last','missing','夜航 😀']){
 if(controlled&&initial===undefined)continue;
 const options=[make(''),...items];
 cases.push({options,initial,controlled,required:true,name:'choice',disabled:false,steps:[
  'End','reset','ArrowDown','reset',{initial:'last'},'Home','reset',
  {options:[...options].reverse()},'End','reset',{options:[]},'reset',{options},'End','reset'
 ]});
}
for(const options of [
 [make('locked',0,true),make('archive',2),make('first'),make('last')],
 [make('x',0,true),make('y',2)],
 [make('first'),make('same'),make('same'),make('last')],
 longList
]){
 for(const initial of [undefined,'missing',options.at(-1).value]){
  cases.push({options,initial,required:true,name:'choice',disabled:false,steps:['End','reset','Home','reset','reset']});
 }
}
for(const controlled of [false,true])for(const exit of ['Tab','Shift+Tab','Backtab','Escape','Enter','Space','Alt+ArrowUp','Alt+ArrowDown','F4']){
 cases.push({options:[make('first'),make('locked',0,true),make('archive',2),make('last'),make('end')],
  name:'choice',initial:'first',controlled,popup:true,required:true,disabled:false,
  steps:[exit.startsWith('Alt+')||exit==='F4'?exit:'Space','ArrowDown',exit,exit==='Shift+Tab'||exit==='Backtab'?'Shift+Tab':'Tab']});
}
for(const layout of ['plain','grouped','disabled-groups','disabled-rows']){
 const options=Array.from({length:40},(_,i)=>make('Item '+i,
  i%2?(layout==='grouped'?1:layout==='disabled-groups'?2:0):0,layout==='disabled-rows'&&i%2===1));
 for(const [start,key] of [[0,'PageDown'],[10,'PageDown'],[20,'PageUp'],[38,'PageUp'],[30,'PageDown'],[4,'PageUp'],[10,'ArrowLeft'],[10,'ArrowRight']]){
  cases.push({options,initial:options[start].value,name:'choice',required:true,disabled:false,popup:true,
   steps:['Space',key,'Enter']});
 }
}
for(const sequence of [
 ['a'],['a','a'],['a','p','r'],['a','a','p'],['a','x','b'],['a','ArrowDown','b'],
 ['b','l','u','e','Space','s'],['a','Home','p'],['a','End','a'],['a','wait','b'],
 ['a','Backspace','b'],['a','ArrowRight','p'],['a','Space','b'],['a','a','a','a','a'],
 ['b','l','Home','u'],['b','b','a'],['a','p','Backspace','l']
]){
 cases.push({options:letters,initial:'Start',name:'choice',required:true,disabled:false,popup:true,
  steps:['Space',...sequence,'Enter']});
}
for(const popup of [false,true]){
 const options=[make('Start'),{...make(' raw\tvalue '),label:' \tBlue\r\n  Sky\f '},
  {...make('cloud'),label:'Blue   Cloud'}, {...make('wide'),label:'\u00a0Blue\u3000Sky'}, {...make('blank'),label:'\t  \n'}];
 for(const keys of [['b'],['b','l','u','e','Space','c'],['End'],['End','ArrowUp']]){
  cases.push({options,initial:'Start',name:'choice',required:true,disabled:false,popup,
   steps:popup?['Space',...keys,'Enter']:keys});
 }
}
async function baseline(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'select-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   c.trace=[await page.evaluate(args=>window.mount(...args),[c,i])];
   for(const key of c.steps){
    if(key==='reset')await page.evaluate(()=>document.querySelector('form').reset());
    else if(typeof key==='object')await page.evaluate(patch=>window.replaceOptions(patch),key);
    else if(key==='blur')await page.evaluate(()=>{const el=document.querySelector('select');el.blur();el.focus()});
    else if(key==='wait')await page.waitForTimeout(1100);else await page.keyboard.press(key==='Backtab'?'Shift+Tab':key);
    if(c.popup)await page.waitForTimeout(120);
    c.trace.push(await page.evaluate(()=>window.read()));
   }
  }
 }finally{await browser.close()}
}
async function verify(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const keys=['DownArrow','UpArrow','LeftArrow','RightArrow','Home','End','PageUp','PageDown','Space','Tab','Shift','Alt','F4','Backspace','Backtab','Escape','Return'].map(k=>'out property <string> k'+k+':Key.'+k+';').join(' ');
 const Probe=slint.loadSource(`
  import { RSelect, SelectOption } from "../base/select.slint";
  export component Probe inherits Window {
   width:220px; height:64px;
   ${keys}
   in property <[SelectOption]> items;
   in property <bool> mandatory;
   in property <bool> disabled;
   in property <bool> provided;
   in property <string> initial;
   in property <bool> controlled;
   in property <string> field;
   out property <bool> expanded: item.expanded;
   out property <int> pos: item.index;
   out property <string> data:item.value;
   out property <string> caption:item.text;
   out property <string> name:item.name;
   out property <bool> missing:item.value-missing;
   out property <bool> include:item.submits-value;
   out property <bool> pending:item.resolving || item.searching;
   out property <string> log;
   out property <int> count;
   other:=FocusScope {width:1px;height:1px;}
   out property <string> target:item.focused?"select":other.has-focus?"previous":next.has-focus?"next":"";
   public function refocus(){other.focus();item.focus();}
   public function reset(){item.reset();}
   public function synchronize(){item.synchronize-value();}
   public function activate(){ item.focus(); }
   item := RSelect {
    x:4px; y:4px; width:210px;
    options:root.items; groups:[{label:"Group"},{label:"Group",disabled:true}];
    name:root.field; required:root.mandatory; enabled:!root.disabled;
    default-value:root.initial; has-default-value:root.provided && !root.controlled;
    controlled:root.controlled; controlled-value:root.initial; has-controlled-value:root.controlled;
    selection-changed(i,v) => {root.count += 1;root.log += "|" + v;}
   }
   next:=FocusScope {width:1px;height:1px;}
  }`,path.join(__dirname,'select-probe.slint'),{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
 const errors=[];
 let checks=0;
 try{
  for(const [id,c] of cases.entries()){
   const ui=new Probe({controlled:!!c.controlled,field:c.name,mandatory:c.required,disabled:c.disabled,items:model(c.options),initial:c.initial??'',provided:c.initial!==undefined});
   try{
    if(c.steps.length){ui.show();ui.window.dispatchEvent({type:'window-active-changed',active:true});ui.activate()}
    await wait(4);
    for(const [i,key] of [null,...c.steps].entries()){
     if(key==='reset'){ui.reset();}else if(key&&typeof key==='object'){
      if(key.options)ui.items=model(key.options);
      if('initial' in key){
       const same=ui.initial===key.initial;
       ui.initial=key.initial;ui.provided=true;
       if(same&&c.controlled)ui.synchronize();
      }
      await wait(8);
     }else if(key==='blur')ui.refocus();else if(key==='wait')await wait(1100);else if(key){
      const parts=key.split('+'),button=parts.pop(),modifier=parts[0];
      if(modifier)ui.window.dispatchEvent({type:'key-pressed',text:ui['k'+modifier]});
      const text=button==='Enter'?ui.kReturn:button.length===1?button:ui['k'+button.replace(/^Arrow(.+)$/,'$1Arrow')];
      for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
      if(modifier)ui.window.dispatchEvent({type:'key-released',text:ui['k'+modifier]});
     }
     if(key!=='PageDown'&&key!=='PageUp'||!c.popup){
      if(c.popup)await wait(25);
      for(let n=0;ui.pending&&n<50;n++)await wait(5);
     }
     assert(!ui.pending,"Pending "+id);
     const actual=[ui.pos,ui.data,ui.caption,ui.missing,ui.include?[[ui.name,ui.data]]:[],ui.count,ui.log.slice(1),...(c.steps.length?[ui.target]:[]),...(c.popup?[ui.expanded]:[])];
     checks++;
     try{assert.deepEqual(actual,c.trace[i])}catch{errors.push({id,key,actual,expected:c.trace[i]})}
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(file+'.log',JSON.stringify({cases:cases.length,checks,errors})+'\n');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,15)));
}
const fs=require('node:fs'),dir=path.resolve(__dirname,'../.local'),file=path.join(dir,'select-form.json');
async function run(){
 if(process.argv.includes('--private-desktop')){
  const snapshots=JSON.parse(fs.readFileSync(file,'utf8'));
  assert.equal(snapshots.length,cases.length);
  cases.forEach((c,i)=>{c.trace=snapshots[i]});
  return verify();
 }
 fs.mkdirSync(dir,{recursive:true});
 await baseline();
 fs.writeFileSync(file,JSON.stringify(cases.map(c=>c.trace)));
 fs.writeFileSync(file+'.log','');
 const child=require('node:child_process').spawnSync('python',['-c',
  "import sys,shutil;sys.path.insert(0,'reference');from hidden_viewer import run_hidden;run_hidden(shutil.which('node'),'reference/select-form.cjs','--private-desktop',timeout=100)"],
  {cwd:path.resolve(__dirname,'..'),stdio:'inherit'});
 console.log(fs.readFileSync(file+'.log','utf8'));assert.equal(child.status,0);
}
run().catch(e=>{if(process.argv.includes('--private-desktop'))fs.appendFileSync(file+'.log',String(e.stack));console.error(e);process.exitCode=1});
