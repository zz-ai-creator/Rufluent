const assert=require('node:assert/strict'),path=require('node:path');
const {chromium}=require('playwright-core');
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,TagPicker,TagPickerInput,TagPickerButton,TagPickerControl,TagPickerList,TagPickerOption,TagPickerGroup,Tag} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.mount=(c,id)=>{
  const events=[];
  function Case(){
   const [items,set]=React.useState(c.populated?['Design']:[]);
   return <FluentProvider theme={webLightTheme} dir={c.rtl?'rtl':'ltr'}><form onSubmit={e=>e.preventDefault()}>
    <TagPicker disabled={c.disabled} selectedOptions={items} onOptionSelect={(_,d)=>{events.push(['option',d.value]);set(d.selectedOptions)}}>
     <TagPickerControl>
      <TagPickerGroup>{items.map(s=><Tag key={s} value={s}>{s}</Tag>)}</TagPickerGroup>
      {c.button?<TagPickerButton name={c.name}/>:<TagPickerInput name={c.name} readOnly={c.locked} required minLength={c.min} maxLength={c.max} pattern={c.min?undefined:"[a-z]+"}
       onInput={e=>events.push(['input',e.target.value])} onChange={e=>events.push(['change',e.target.value])}/>}
     </TagPickerControl>
     <TagPickerList>{['Design','Motion'].map(s=><TagPickerOption key={s} value={s}>{s}</TagPickerOption>)}</TagPickerList>
    </TagPicker>
   </form></FluentProvider>
  }
  flushSync(()=>root.render(<Case key={id}/>));
  const form=document.querySelector('form'),el=form.querySelector('[role=combobox]');
  el.focus();
  let failed=0;
  el.addEventListener('invalid',()=>failed++);
  window.read=()=>[el.value||'',[...new FormData(form)],el.willValidate,el.validity.tooShort,el.validationMessage,el.checkValidity(),failed,events.splice(0),
   [...form.querySelectorAll('.fui-Tag')].map(t=>t.textContent)];
 };`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const cases=[];
for(const mode of ['normal','disabled','readonly','anonymous','button'])
 for(const populated of [true,false])for(const rtl of [true,false]){
  const button=mode==='button';
  cases.push({button,populated,rtl,disabled:mode==='disabled',locked:mode==='readonly',name:mode==='anonymous'?'':'tags',
   actions:button?[null,'ArrowDown','Enter','Escape','reset']:[
    null,'m','1','custom','reset','clear','Backspace','Enter','Escape','Backspace','Backspace','d','Enter','reset']});
 }
for(const rtl of [false,true])for(const key of ['d','Space','Delete','Enter']){
 cases.push({button:false,populated:true,rtl,disabled:false,locked:false,name:'tags',
  actions:[null,'Backspace',key,'Backspace','Backspace','m','Escape']});
}
for(const rtl of [false,true])cases.push({button:false,populated:true,rtl,disabled:false,locked:false,name:'tags',
 actions:[null,'Backspace','Space:down','Space:down','Space:up','m','Escape']});
for(const rtl of [true,false])for(const populated of [false,true])for(const max of [0,3,4,6]){
 cases.push({button:false,populated,rtl,disabled:false,locked:false,name:'tags',min:3,max,
  actions:[null,'a','reset','b',{insert:'😀中'},'reset',{fill:'中😀a文'},{fill:'ab文'},
   {from:1,to:2},{insert:'😀XY'},'custom','reset','clear',{fill:'😀'},'reset','Escape']});
}
for(const rtl of [true,false])for(const populated of [false,true]){
 cases.push({button:false,populated,rtl,disabled:false,locked:false,name:'tags',min:3,max:20,
  actions:[null,...['👍🏽','🇯🇵','👩‍💻','👨‍👩‍👧‍👦','1️⃣','é'].flatMap(s=>[{fill:'中'+s},'Backspace','reset']),
   ...['中e\u0301','中👍🏽','中🇯🇵','中👩‍💻'].flatMap(raw=>[{raw},'Backspace','reset'])]});
}
async function capture(){
 const browser=await chromium.launch({channel:'chrome',args:['--lang=en-US']});
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const [id,c] of cases.entries()){
   await page.evaluate(args=>window.mount(...args),[c,id]);
   c.trace=[];
   for(const key of c.actions){
    if(key==='reset')await page.evaluate(()=>document.querySelector('form').reset());
    else if(key==='custom'||key==='clear')await page.evaluate(k=>document.querySelector('input').setCustomValidity(k==='custom'?'Rejected':''),key);
    else if(key?.raw)await page.locator('input').fill(key.raw);
    else if(key?.fill)await page.locator('input').fill(key.fill);
    else if(key?.insert)await page.keyboard.insertText(key.insert);
    else if(key?.from!==undefined)await page.locator('input').evaluate((el,k)=>el.setSelectionRange(k.from,k.to),key);
    else if(key?.includes(':'))await page.keyboard[key.split(':')[1]]('Space');
    else if(key)await page.keyboard.press(key);
    c.trace.push(await page.evaluate(()=>window.read()));
   }
  }
 }finally{await browser.close()}
}
async function verify(){
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui');
 const Probe=slint.loadFile(path.join(__dirname,'tag-picker-form.slint'),{style:'fluent',quiet:true}).Probe;
 slint.runEventLoop({quitOnLastWindowClosed:false});
 const errors=[];
 let checks=0;
 try{
  for(const [id,c] of cases.entries()){
   const tags=c.populated?['Design']:[],events=[];
   const ui=new Probe({shortest:c.min??-1,longest:c.max??-1,button:c.button,disabled:c.disabled,locked:c.locked,reverse:c.rtl,field:c.name});
   const sync=()=>{ui.tags=tags.map(value=>({value,text:value}))};
   sync();
   ui.RTextEditing.utf16_length=require('../host/editing.cjs').utf16Length;
   ui.RTextEditing.emoji_backspace=require('../host/editing.cjs').emojiBackspace;
   ui.RTextEditing.limit_edit=require('../host/editing.cjs').limitEdit;
   ui.RTextEditing.pattern_mismatch=require('../host/editing.cjs').patternMismatch;
   ui.record=(kind,v)=>{
    events.push([kind==='dismiss'?'option':kind,v]);
    if(kind==='dismiss'&&tags.includes(v)){tags.splice(tags.indexOf(v),1);sync()}
    if(kind==='option'&&!tags.includes(v)){tags.push(v);sync()}
   };
   const send=e=>ui.window.dispatchEvent(e);
   send({type:'window-active-changed',active:true});ui.start();
   for(const [i,key] of c.actions.entries()){
    if(key==='custom'||key==='clear')ui.error=key==='custom'?'Rejected':'';
    else if(key==='reset')ui.reset();
    else if(key?.raw)ui.replace(key.raw);
    else if(key?.from!==undefined)ui.select(key.from,key.to);
    else if(key?.fill||key?.insert){
     if(key.fill)ui.select(0,Buffer.byteLength(ui.data));
     for(const type of ['key-pressed','key-released'])send({type,text:key.fill||key.insert});
    }
    else if(key?.includes(':'))send({type:key.endsWith('down')?'key-pressed':'key-released',text:ui.space});
    else if(key&&key!=='reset')for(const type of ['key-pressed','key-released'])
     send({type,text:({Space:ui.space,Delete:ui.del,Enter:ui.enter,Escape:ui.escape,Backspace:ui.back,ArrowDown:ui.down})[key]||key});
    await new Promise(r=>setTimeout(r,10));
    const actual=[ui.data,ui.include?[[c.name,ui.data]]:[],ui.validates,ui.short_text,ui.message,ui.check(),ui.failures,events.splice(0),tags.slice()];
    checks++;
    try{assert.deepEqual(actual,c.trace[i])}catch{errors.push([id,i,key,actual,c.trace[i]])}
   }
   ui.hide();
  }
 }finally{slint.quitEventLoop()}
 console.log(checks,'snapshots',errors.length,'differences');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,5)));
}
capture().then(verify).then(()=>{
 if(process.argv.includes('--native'))require('./compiled-form.cjs')('tag-picker-form',cases);
}).catch(e=>{console.error(e);process.exitCode=1});
