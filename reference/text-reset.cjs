const assert=require('node:assert/strict'),path=require('node:path');
const cases=[];
const patterns=process.argv.includes('--patterns');
const messages=process.argv.includes('--messages');
const locales=messages||patterns?['en-US','zh-CN','zh-TW','ja-JP','ko-KR']:['en-US'];
const validity=process.argv.includes('--validity');
const minimum=process.argv.includes('--minimum');
const keys=process.argv.includes('--keys');
const insertLines=process.argv.includes('--insert-lines');
const payload='First\r\n中\n🙂End';
const lines=process.argv.includes('--lines');
const caretRanges=process.argv.includes('--caret-ranges');
const caret=caretRanges||process.argv.includes('--caret');
const ranges=process.argv.includes('--ranges');
const limits=ranges||keys||process.argv.includes('--limits');
if(patterns){
 for(const locale of locales)for(const kind of ['Input','SearchBox'])
  for(const [pattern,initial] of [['[A-Z]{2}','AB'],['a|b','ab'],['','a'],['[','a'],['[0-9]+',''],['\\p{Letter}+','中文'],['[\\p{Letter}&&\\p{ASCII}]+','中'],['.','🙂']])
   cases.push({kind,mode:'default',locale,pattern,initial});
}else if(caretRanges){
 for(const kind of ['Input','Textarea','SearchBox'])for(const mode of ['default','accept','transform','reject','locked'])
  for(const backward of [true,false])for(const initial of ['A🙂Z','中ab文'])
   cases.push({kind,initial,mode,backward});
}else if(insertLines){
 for(const kind of ['Input','Textarea','SearchBox'])for(const mode of ['default','accept','reject','transform'])
  for(const initial of ['','Z','XYZ'])cases.push({kind,mode,initial});
}else if(lines){
 for(const kind of ['Input','Textarea','SearchBox'])for(const mode of ['default','reject','accept','transform','locked','disabled'])
  for(const initial of ['\r\n','A\rB\n中\r\n🙂','\n\n','a\u2028b\u2029c'])cases.push({kind,mode,initial});
}else if(ranges){
 for(const kind of ['Input','Textarea','SearchBox'])for(const limit of [2,3,4,5,6,7,8])
  for(const backward of [true,false])for(const initial of ['A🙂Z','中ab文'])
   cases.push({kind,mode:'default',initial,limit,backward});
}else if(messages){
 for(const locale of locales)for(const kind of ['Input','Textarea','SearchBox'])
  for(const initial of ['','X'])cases.push({kind,mode:'default',initial,locale});
}else if(limits){
 for(const kind of ['Input','Textarea','SearchBox'])for(const limit of [0,1,2,3,4,5,6,7])
  for(const initial of ['','Z'])cases.push({kind,mode:'default',initial,limit});
}else
for(const kind of ['Input','Textarea','SearchBox'])for(const mode of ['default','reject','accept','transform','locked','disabled'])
 for(const initial of ['','Start','初始🙂'])cases.push({kind,mode,initial});
const steps=minimum?['mount','select','a','relax','tighten','lock','unlock','reset','b','replace','select','🙂','中','a','Backspace','disable','enable','select','Backspace']:limits?['mount','Home','中','🙂','a','Backspace','select','🙂','中','a','b','select','A🙂中B','End','b']:['mount','rebind','select','a','reset','b','reset','replace','reset','select','Backspace','reset'];
function actions(kind){
 if(patterns)return ['mount','check','Enter','error','check','clear','lock','check','unlock','disable','check','enable','select','a','check','Enter','select','Backspace','check'];
 if(caretRanges)return ['mount','range','Tab','Shift+Tab','a','Home','Tab','Shift+Tab','b'];
 if(caret)return ['mount','a','Home','rebind','b','select','Tab','Shift+Tab','a','replace','End','Backspace'];
 if(insertLines)return ['mount','Home',payload,'b','select',payload];
 if(ranges)return ['range',keys?'🙂':'A🙂中B','b'];
 if(messages)return ['mount','error','clear','select','a','error','lock','unlock','revise','disable','enable','clear','b','relax','tighten','select','🙂','中','a','select','Backspace','reset'];
 if(validity){
  const sequence=['mount','error','select','a','reset','lock','unlock','disable','enable','revise','clear','select','Backspace'];
  return sequence.flatMap(s=>[s,...(['mount','error','reset','lock','disable','revise','clear','Backspace'].includes(s)?(kind!=='Textarea'?['check','Enter']:['check']):[])]);
 }
 if(!minimum||kind==='Textarea')return steps;
 return steps.flatMap(s=>['mount','a','relax','tighten','reset','中','Backspace'].includes(s)?[s,'Enter']:[s]);
}
async function trace(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Input,Textarea,SearchBox,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.mount=({kind,mode,initial,limit,min,pattern},id)=>{
  const Field={Input,Textarea,SearchBox}[kind];
  let data=initial,events=[],locked=false,disabled=false;
  const controlled=['reject','accept','transform'].includes(mode);
  const render=()=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme}><form key={id} onSubmit={e=>{e.preventDefault();events.push(["submit",el.value])}}>
   <Field pattern={pattern} minLength={min} maxLength={limit} name="query" required readOnly={locked||mode==='locked'} disabled={disabled||mode==='disabled'}
    {...(controlled?{value:data}:{defaultValue:data})}
    onChange={(_,d)=>{events.push(d.value);if(mode==='accept'||mode==='transform'){data=mode==='transform'?d.value+'!':d.value;render()}}}/>
  </form>${caret?'<button type="button">Next</button>':''}</FluentProvider>));
  render();
  const el=document.querySelector('input,textarea');
  el.addEventListener('invalid',()=>events.push(['invalid',el.value]));
  el.focus();
  window.act=step=>{
   if(step==='error')el.setCustomValidity('Already used');
   if(step==='revise')el.setCustomValidity('名称重复🙂');
   if(step==='clear')el.setCustomValidity('');
   if(step==='check')events.push(['checked',el.checkValidity()]);
   if(step==='select'&&!el.disabled)el.select();
   if(step==='reset')el.form.reset();
   if(step==='relax'||step==='tighten'){min=step==='relax'?1:4;render()}
   if(step==='lock'||step==='unlock'){locked=step==='lock';render()}
   if(step==='disable'||step==='enable'){disabled=step==='disable';render();if(!el.disabled)el.focus()}
   if(step==='rebind'||step==='replace'){data=step;render()}
  };
  window.read=()=>[el.value,el.willValidate&&el.validity.valueMissing,[...new FormData(el.form)],events.slice(),el.willValidate&&el.validity.tooShort,
   el.willValidate,el.validity.valid,el.validity.customError,el.validity.customError?el.validationMessage:'',el.validationMessage,el.validity.patternMismatch];
 };
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 for(const locale of locales){
 const browser=await require('playwright-core').chromium.launch({channel:'chrome',args:['--lang='+locale]});
 try{
  const p=await browser.newPage({locale});
  const cdp=await p.context().newCDPSession(p);
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  for(const [i,c] of cases.entries()){
   if((patterns||messages)&&c.locale!==locale)continue;
   c.min=minimum||messages?4:undefined;await p.evaluate(args=>mount(...args),[c,i]);c.snapshots=[];
   for(const step of actions(c.kind)){
    if(step===payload)await p.keyboard.insertText(payload);
    else if(step==='range')await p.locator('textarea,input').evaluate((el,rev)=>el.setSelectionRange(1,3,rev?'backward':'forward'),c.backward);
    else if((minimum||messages) && ['🙂','中'].includes(step))await p.keyboard.insertText(step);
    else if(keys && ['中','🙂'].includes(step))await cdp.send('Input.dispatchKeyEvent',{type:'char',text:step});
    else if(limits && !['mount','select','a','b','Home','End','Backspace'].includes(step))await p.keyboard.insertText(step);
    else if(['Tab','Shift+Tab','a','b','Backspace','Home','End','Enter'].includes(step))await p.keyboard.press(step);
    else await p.evaluate(s=>act(s),step);
    c.snapshots.push(await p.evaluate(withRange=>{
     const result=read();
     if(withRange){
      const el=document.querySelector('textarea,input');
      const bytes=i=>new TextEncoder().encode(el.value.slice(0,i)).length;
      result.push(bytes(el.selectionStart),bytes(el.selectionEnd),el.selectionDirection==='backward');
     }
     return result;
    },ranges||caret));
   }
  }
 }finally{await browser.close()}
 }
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),errors=[];
 const wait=()=>new Promise(resolve=>setTimeout(resolve,10));
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const [kind,component,file,event] of [['Input','RInput','field','edited'],['Textarea','RTextArea','inputs','draft'],['SearchBox','RSearchBox','search','edited']]){
   for(const controlled of [false,true]){
    const Probe=slint.loadSource(`
     import { ${component} } from "../base/${file}.slint";
     export { RTextEditing } from "../base/inputs.slint";
     export component Probe inherits Window {
      width:300px; height:120px;
      in-out property <string> data;
      in property <int> limit;
      in property <string> rule;
      in property <bool> has-rule;
      out property <bool> mismatch:${kind==='Textarea'?'false':'box.pattern-mismatch'};
      in property <string> locale;
      out property <string> validation-message:box.validation-message;
      in property <int> minimum;
      out property <bool> short-value:box.too-short;
      public function reset-form(){box.reset-form();}
      out property <string> home-key:Key.Home;
      out property <string> end-key:Key.End;
      in property <bool> accept;
      in property <bool> transform;
      in property <bool> disabled;
      in property <bool> locked;
      out property <string> actual:box.form-value;
      out property <bool> include:box.submits-value;
      out property <bool> missing:box.value-missing;
      out property <string> erase:Key.Backspace;
      out property <string> enter:Key.Return;
      in-out property <string> message <=> box.custom-validity;
      out property <bool> candidate:box.will-validate;
      out property <bool> valid:box.valid;
      out property <bool> custom:box.custom-error;
      out property <string> active-message:box.active-custom-message;
      callback failed(string);
      public function check() -> bool { return box.check-validity(); }
      callback submit-text(string);
      callback changed-text(string);
      public function activate(){ if !disabled {box.focus();} }
      out property <string> tab-key:Key.Tab;
      out property <string> shift-key:Key.Shift;
      public function range(a:int,b:int){box.set-selection-offsets(a,b);}
      out property <int> start:box.selection-start-byte();
      out property <int> end:box.selection-end-byte();
      out property <bool> backward:box.selection-backward();
      public function select(){ if !disabled {box.select-all();} }
      box:=${component} {
       ${kind==='Textarea'?'':'pattern:root.rule; pattern-enabled:root.has-rule;'}
       lang:root.locale; name:"query"; min-length:root.minimum; max-length:root.limit; width:240px; enabled:!root.disabled; read-only:root.locked; required:true;
       ${controlled?'controlled:true; value:root.data;':'default-value:root.data;'}
       ${kind!=='Textarea'?'submitted(s)=>{root.submit-text(s);}':''}
       validation-failed => {root.failed(self.form-value);}
       ${event}(s)=>{root.changed-text(s); if root.accept {root.data=s;} else if root.transform {root.data=s+"!";} }
      }
      ${caret?'FocusScope { y:100px; height:12px; }':''}
     }`,path.join(__dirname,'text-reset.slint'),{style:'fluent',quiet:true}).Probe;
    for(const c of cases.filter(c=>c.kind===kind && controlled===['reject','accept','transform'].includes(c.mode))){
     const edits=[],ui=new Probe({rule:c.pattern??'',has_rule:c.pattern!==undefined,locale:c.locale??'en-US',minimum:c.min??-1,limit:c.limit??-1,data:c.initial,accept:c.mode==='accept',transform:c.mode==='transform',disabled:c.mode==='disabled',locked:c.mode==='locked'});
     ui.RTextEditing.pattern_mismatch=require('../host/editing.cjs').patternMismatch;
     ui.RTextEditing.commit_advance=require('../host/editing.cjs').commitAdvance;
     ui.RTextEditing.utf16_length=require('../host/editing.cjs').utf16Length;
     ui.RTextEditing.limit_edit=require('../host/editing.cjs').limitEdit;
     ui.RTextEditing.emoji_backspace=require('../host/editing.cjs').emojiBackspace;
     ui.failed=s=>{edits.push(['invalid',s])};
     ui.submit_text=s=>{edits.push(['submit',s])};
     ui.changed_text=s=>{edits.push(s)};
     try{
      await wait();ui.window.dispatchEvent({type:'window-active-changed',active:true});ui.activate();
      for(const [i,step] of actions(kind).entries()){
       ui.RTextEditing.commit_source=step===payload?step:'';
       ui.RTextEditing.committing_text=step===payload||step==='A🙂中B'||(!keys&&['中','🙂'].includes(step));
       if(step==='error')ui.message='Already used';
       if(step==='revise')ui.message='名称重复🙂';
       if(step==='clear')ui.message='';
       if(step==='check')edits.push(['checked',ui.check()]);
       if(step.endsWith('Tab')){
        if(step==='Shift+Tab')ui.window.dispatchEvent({type:'key-pressed',text:ui.shift_key});
        for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui.tab_key});
        if(step==='Shift+Tab')ui.window.dispatchEvent({type:'key-released',text:ui.shift_key});
       }
       if(step==='range'){
        const a=Buffer.byteLength(c.initial.slice(0,1)),b=Buffer.byteLength(c.initial.slice(0,3));
        ui.range(c.backward?b:a,c.backward?a:b);
       }
       if(step==='select')ui.select();
       if(step==='replace'||step==='rebind')ui.data=step;
       if(step==='relax'||step==='tighten')ui.minimum=step==='relax'?1:4;
       if(step==='lock'||step==='unlock')ui.locked=step==='lock'||c.mode==='locked';
       if(step==='disable'||step==='enable'){
        ui.disabled=step==='disable'||c.mode==='disabled';
        if(!ui.disabled)ui.activate();
       }
       if([payload,'a','b','🙂','中','A🙂中B','Backspace','Home','End','Enter'].includes(step))for(const type of ['key-pressed','key-released'])
        ui.window.dispatchEvent({type,text:({Enter:ui.enter,Backspace:ui.erase,Home:ui.home_key,End:ui.end_key})[step]??(step===payload?ui.RTextEditing.normalize_commit(step,kind==='Textarea'):step)});
       if(step==='reset')ui.reset_form();
       await wait();
       const actual=[ui.actual,ui.missing,ui.include?[['query',ui.actual]]:[],edits.slice(),ui.short_value,ui.candidate,ui.valid,ui.custom,ui.active_message,ui.validation_message,ui.mismatch];
       if(ranges||caret)actual.push(ui.start,ui.end,ui.backward);
       try{assert.deepEqual(actual,c.snapshots[i])}catch{errors.push([kind,c.locale??c.limit,c.mode,c.initial,i,actual,c.snapshots[i]])}
      }
     }finally{ui.hide()}
    }
   }
  }
 }finally{slint.quitEventLoop()}
 console.log(cases.reduce((n,c)=>n+actions(c.kind).length,0),'text snapshots',errors.length,'differences');
 if(caret)for(const [kind,mode] of Array.from(new Set(errors.map(e=>e[0]+':'+e[2]))).map(x=>x.split(':'))){
  const list=errors.filter(e=>e[0]===kind&&e[2]===mode);
  console.log(kind,mode,[...new Set(list.map(e=>e[4]))],list[0][5].slice(-3),list[0][6].slice(-3));
 }
 for(const e of errors.filter((e,i)=>i===errors.findIndex(x=>x[0]===e[0]&&x[1]===e[1]&&x[3]===e[3])))console.log(JSON.stringify(e));
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,3)));
}
trace().then(native).catch(e=>{console.error(String(e).slice(0,900));process.exitCode=1});
