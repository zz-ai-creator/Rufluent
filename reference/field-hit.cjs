const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const cases=[];
for(const size of ['small','medium','large'])for(const horizontal of [false,true])
 for(const rtl of [false,true])for(const required of [false,true])for(const disabled of [false,true])
  cases.push({size,horizontal,rtl,required,disabled});
async function trace(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Field,Input,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.mount=({size,horizontal,rtl,required,disabled})=>{
  flushSync(()=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <Field size={size} orientation={horizontal?'horizontal':'vertical'} required={required}
     label="Name" style={{position:'absolute',left:12,top:12,width:300}}>
    <Input disabled={disabled}/>
   </Field>
  </FluentProvider>));
  const label=document.querySelector('label'),control=label.control;
  window.reset=()=>{control.blur();window.hits=0};
  control.onclick=()=>window.hits++;
  window.read=()=>[window.hits,control===document.activeElement];
  const {left,right,top,bottom}=label.getBoundingClientRect();
  const x=Math.floor((left+right)/2),y=Math.floor((top+bottom)/2);
  const points=[[x,top],[x,bottom-1],[x,y],[x,top-1],[x,bottom],
   [Math.ceil(left),y],[Math.floor(right-1),y],[Math.floor(left-1),y],[Math.ceil(right+1),y]];
  return points.map(([x,y])=>({x,y}));
 };
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  for(const c of cases){
   const points=await p.evaluate(o=>mount(o),c);
   c.steps=[];
   const gestures=points.map(pos=>[pos,pos]);
   for(const [start,end] of [[0,1],[1,0],[2,3],[3,2],[0,8],[8,0]])
    gestures.push([points[start],points[end]]);
   for(const [pos,release] of gestures){
    await p.evaluate(()=>reset());
    if(pos===release)await p.mouse.click(pos.x,pos.y);
    else{
     await p.mouse.move(pos.x,pos.y);await p.mouse.down();
     await p.mouse.move(release.x,release.y);await p.mouse.up();
    }
    c.steps.push({pos,release,expected:await p.evaluate(()=>read())});
   }
  }
 }finally{await browser.close()}
}
async function native(){
 process.env.SLINT_BACKEND='winit-skia-software';
 process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui');
 const Probe=slint.loadSource(`
 import { RField, RInput, FieldSize } from "../base/field.slint";
 export component Probe inherits Window {
  width:330px; height:160px;
  in property <FieldSize> size;
  in property <bool> rtl;
  in property <bool> disabled;
  in property <bool> required;
  in property <bool> horizontal;
  out property <bool> focused:input.focused;
  out property <int> hits;
  public function reset(){other.focus(); hits=0;}
  other:=FocusScope {y:140px; height:10px;}
  RField {
   x:12px; y:12px; width:300px; height:self.preferred-height;
   size:root.size; required:root.required; label:"Name"; rtl:root.rtl; horizontal:root.horizontal;
   label-clicked=>{if input.enabled {root.hits+=1;input.focus();}}
   input:=RInput {size:root.size; enabled:!root.disabled; rtl:root.rtl;}
  }
 }`,path.join(__dirname,'field-hit.slint'),{style:'fluent',quiet:true}).Probe;
 const failures=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const {steps,...props} of cases){
   const ui=new Probe(props);
   try{
    ui.window.dispatchEvent({type:'window-active-changed',active:true});
    for(const step of steps){
     ui.reset();
     const send=(type,position)=>ui.window.dispatchEvent({type,position,button:'left'});
     send('pointer-moved',step.pos);send('pointer-pressed',step.pos);
     if(step.pos!==step.release)send('pointer-moved',step.release);
     send('pointer-released',step.release);
     step.actual=[ui.hits,ui.focused];
     try{assert.deepEqual(step.actual,step.expected)}catch{failures.push([props,step])}
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(path.resolve(__dirname,'../.local/field-hit.json'),JSON.stringify(cases));
 const n=cases.flatMap(c=>c.steps).length;
 console.log(n,'label hit tests',failures.length,'differences');
 assert.equal(n,720);assert.equal(failures.length,0,JSON.stringify(failures.slice(0,3)));
}
trace().then(native).catch(e=>{console.error(String(e).slice(0,850));process.exitCode=1});
