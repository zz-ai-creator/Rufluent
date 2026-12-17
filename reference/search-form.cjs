const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=[];
for(const rtl of [false,true])for(const initial of ['','夜航 😀'])for(const state of ['editable','controlled','accept','transform','readonly','disabled','anonymous','optional','no-clear'])
 cases.push({rtl,initial,field:state==='anonymous'?'':'搜索',disabled:state==='disabled',locked:state==='readonly',controlled:['controlled','accept','transform'].includes(state),required:state!=='optional',dismissible:state!=='no-clear',state});
const actions=['initial','Escape','a','Enter','down','cancel','Tab','Shift+Tab','down','up','clear','Escape','Enter','Tab','Shift+Tab','b','Escape'];
async function trace(){
 const code=require('esbuild').buildSync({entryPoints:[path.join(__dirname,'search-form.jsx')],bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   await p.evaluate(args=>window.mount(...args),[c,i]);
   c.steps=[];
   for(const a of actions){
    if(a==='down'||a==='up'||a==='cancel'){
     if(c.dismissible&&!c.disabled){
      if(a==='down'){await p.mouse.move(c.rtl?29:227,26);await p.mouse.down()}
      else {if(a==="cancel")await p.mouse.move(254,70);await p.mouse.up();}
     }
    }else if(a==='clear'){
     if(c.dismissible&&!c.disabled)await p.mouse.click(c.rtl?29:227,26);
    }else if(a!=='initial')await p.keyboard.press(a);
    c.steps.push(await p.evaluate(()=>window.snapshot()));
   }
  }
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
 import { RSearchBox } from "../base/search.slint";
 export component Probe inherits Window {
  width:256px; height:76px;
  in property <string> initial;
  in property <string> field;
  in property <bool> reverse;
  in property <bool> mandatory;
  in property <bool> disabled;
  in property <bool> locked;
  in property <bool> controlled;
  in property <bool> accept;
  in property <bool> transform;
  in property <bool> dismissible;
  out property <string> log;
  out property <string> escape-key:Key.Escape;
  out property <string> tab-key:Key.Tab;
  out property <string> shift-key:Key.Shift;
  out property <bool> next-focus:next.has-focus;
  out property <string> enter-key:Key.Return;
  out property <bool> inputFocus:box.input-focused;
  out property <bool> within:box.focused;
  out property <string> data:box.form-value;
  out property <int> start:box.selection-start-byte();
  out property <int> end:box.selection-end-byte();
  out property <string> name:box.name;
  out property <bool> include:box.submits-value;
  out property <bool> missing:box.value-missing;
  public function activate(){if !root.disabled {box.focus();} else {previous.focus();}}
  out property <bool> previous-focus:previous.has-focus;
  previous := FocusScope { y:64px; height:10px; }
  box := RSearchBox {
   x:10px;y:10px;width:236px;height:32px; name:root.field; default-value:root.initial;
   enabled:!root.disabled; rtl:root.reverse; required:root.mandatory;
   read-only:root.locked; controlled:root.controlled; dismissible:root.dismissible;
   edited(s) => {
    root.log+="|edit="+s+(self.input-focused?"I":"D");
    if root.accept { self.value=s; }
    if root.transform { self.value=s+"!"; }
   }
   dismissed => {root.log+="|clear"+(self.input-focused?"I":"D");}
   submitted(s) => {root.log+="|submit";}
  }
  next := FocusScope { y:44px; height:10px; }
 }`,path.join(__dirname,'search-probe.slint'),{style:'fluent',quiet:true}).Probe;
 const wait=()=>new Promise(resolve=>setTimeout(resolve,14));
 slint.runEventLoop({quitOnLastWindowClosed:false});
 const errors=[];
 try{
  for(const c of cases){
   const ui=new Probe({initial:c.initial,field:c.field,mandatory:c.required,disabled:c.disabled,locked:c.locked,reverse:c.rtl,controlled:c.controlled,accept:c.state==='accept',transform:c.state==='transform',dismissible:c.dismissible});
   const send=e=>ui.window.dispatchEvent(e);
   try{
    await wait();send({type:'window-active-changed',active:true});ui.activate();
    for(const [i,a] of actions.entries()){
     if(a==='down'||a==='up'||a==='cancel'){
      if(c.dismissible&&!c.disabled)for(const type of a==='down'?['pointer-moved','pointer-pressed']:a==='cancel'?['pointer-moved','pointer-released']:['pointer-released'])
       send({type,position:a==='cancel'?{x:254,y:70}:{x:c.rtl?29:227,y:26},button:'left'});
     }else if(a==='clear'){
      if(c.dismissible&&!c.disabled)for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x:c.rtl?29:227,y:26},button:'left'});
     }else if(a!=='initial'){
      if(a==='Shift+Tab')send({type:'key-pressed',text:ui.shift_key});
      const text=a.endsWith('Tab')?ui.tab_key:a==='Escape'?ui.escape_key:a==='Enter'?ui.enter_key:a;
      for(const type of ['key-pressed','key-released'])send({type,text});
      if(a==='Shift+Tab')send({type:'key-released',text:ui.shift_key});
     }
     await wait();
     const actual=[ui.data,ui.missing,ui.include?[[ui.name,ui.data]]:[],ui.log,ui.inputFocus,ui.within,ui.next_focus,ui.previous_focus,ui.start,ui.end];
     try{assert.deepEqual(actual,c.steps[i])}catch{errors.push([c.state,c.rtl,c.initial,i,actual,c.steps[i]])}
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 console.log(cases.length*actions.length,'search snapshots',errors.length,'differences');
 const first=new Map();
 for(const e of errors)if(!first.has(e[3]))first.set(e[3],e);
 for(const [i,e] of first)console.log(i,e[0],e[2],e[4].slice(-2),e[5].slice(-2));
 assert.equal(errors.length,0,JSON.stringify([...first.values()]));
}
trace().then(native).catch(e=>{console.error(e);process.exitCode=1});
