const assert=require('node:assert/strict');
const path=require('node:path'),fs=require('node:fs');
const cases=[];
for(const size of ['small','medium','large'])for(const rtl of [false,true])
 for(const horizontal of [false,true])for(const state of ['none','error','warning','success'])
  for(const icon of ['default','hidden','custom'])for(const message of [undefined,'','Check'])
   for(const hint of [undefined,'','Hint'])cases.push({size,rtl,horizontal,state,icon,message,hint});
async function trace(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Field,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=rows=>flushSync(()=>root.render(<>{rows.map(({size,rtl,horizontal,state,icon,message,hint},i)=>
  <FluentProvider key={i} theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
   <Field size={size} label="Name" style={{width:300}} orientation={horizontal?'horizontal':'vertical'}
    validationState={state} validationMessage={message} hint={hint}
    validationMessageIcon={icon==='hidden'?null:icon==='custom'?<svg width="12" height="12"/>:undefined}>
    <div className="box" style={{height:{small:24,medium:32,large:40}[size]}}/>
   </Field>
  </FluentProvider>)}</>));
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  for(let i=0;i<cases.length;i+=108){
   const rows=cases.slice(i,i+108);
   const values=await p.evaluate(batch=>{
    show(batch);
    return [...document.querySelectorAll('.fui-Field')].map(el=>{
     const rect=e=>e.getBoundingClientRect(),base=rect(el);
     const msg=el.querySelector('.fui-Field__validationMessage');
     const icon=el.querySelector('.fui-Field__validationMessageIcon');
     const hint=el.querySelector('.fui-Field__hint');
     return [base.height,!!icon,msg?rect(msg).height:0,msg?parseFloat(getComputedStyle(msg).paddingInlineStart):0,
       icon?rect(icon).left-base.left:0,hint?rect(hint).top-base.top:0,icon?rect(icon).top-base.top:0];
    });
   },rows);
   rows.forEach((r,j)=>r.dom=values[j]);
  }
 }finally{await browser.close()}
}
function native(){
 const slint=require('slint-ui');
 const file=path.resolve(__dirname,'../base/field.slint');
 // Expose measured geometry only in the in-memory probe.
 const source=fs.readFileSync(file,'utf8').replace('    status-icon := Rectangle {',`
    out property <bool> shows:status-icon.visible;
    out property <float> message-height:msg.height/1px;
    out property <float> pad:icon-space/1px;
    out property <float> left-edge:status-icon.x/1px;
    out property <float> icon-top:status-icon.y/1px;
    out property <float> hint-top:note.y/1px;
    status-icon := Rectangle {`)+`
 export component Probe inherits Window {
  in property <FieldSize> size;
  in property <bool> rtl;
  in property <bool> horizontal;
  in property <ValidationState> state;
  in property <string> variant;
  in property <image> empty;
  in property <string> message;
  in property <string> hint;
  in property <bool> has-message;
  in property <bool> has-hint;
  field:=RField {
   width:300px; height:self.preferred-height; label:"Name";
   size:root.size; rtl:root.rtl; horizontal:root.horizontal; validation:root.state;
   message:root.message; hint:root.hint; message-slot:root.has-message; hint-slot:root.has-hint;
   // ICON_OVERRIDE
   validation-icon:root.variant=="custom" ? @image-url("../icons/fluent/Warning12Filled.svg") : root.empty;
  }
  out property <float> total:field.height/1px;
  out property <bool> shows:field.shows;
  out property <float> msg:field.message-height;
  out property <float> pad:root.has-message ? field.pad : 0;
  out property <float> edge:field.shows ? field.left-edge : 0;
  out property <float> icon-top:field.shows ? field.icon-top : 0;
  out property <float> top:root.has-hint ? field.hint-top : 0;
 }`;
 const make=src=>new (slint.loadSource(src,file,{style:'fluent',quiet:true}).Probe)();
 const auto=make(source);
 const hidden=make(source.replace('   // ICON_OVERRIDE','   show-validation-icon:false;'));
 const errors=[];
 for(const c of cases){
  const ui=c.icon==='hidden'?hidden:auto;
  for(const key of ['size','rtl','horizontal','state','icon','message','hint'])ui[key==='icon'?'variant':key]=c[key]??'';
  ui.has_message=c.message!==undefined;ui.has_hint=c.hint!==undefined;
  c.native=[ui.total,ui.shows,ui.msg,ui.pad,ui.edge,ui.top,ui.icon_top];
  try{assert.deepEqual(c.native,c.dom)}catch{errors.push(c)}
 }
 fs.writeFileSync(path.resolve(__dirname,'../.local/field-icons.json'),JSON.stringify(cases));
 console.log(cases.length,'Field layouts',errors.length,'differences');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,3)));
}
trace().then(native).catch(e=>{console.error(String(e).slice(0,1000));process.exitCode=1});
