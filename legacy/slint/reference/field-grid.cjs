const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const cases=[];
for(const size of ['small','medium','large'])for(const rtl of [false,true])
 for(const horizontal of [false,true])for(const label of [undefined,'','Name'])
  for(const required of [false,true])for(const width of [184,247,283,300,321,409])
   for(const minimum of [-1,0,352])cases.push({size,rtl,horizontal,label,required,width,minimum});
async function trace(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Field,Input,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=items=>flushSync(()=>root.render(<>{items.map(({size,rtl,horizontal,label,required,width,minimum},i)=>
  <FluentProvider key={i} dir={rtl?'rtl':'ltr'} theme={webLightTheme} style={{width}}>
   <Field size={size} required={required} label={label} orientation={horizontal?'horizontal':'vertical'}
    validationMessage="Check" hint="Hint">
    {minimum<0?<Input root={{className:"slot"}}/>:<div className="slot" style={{height:{small:24,medium:32,large:40}[size],minWidth:minimum}}/>}
   </Field>
  </FluentProvider>)}</>));
 `},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const browser=await require('playwright-core').chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  for(let start=0;start<cases.length;start+=90){
   const batch=cases.slice(start,start+90);
   const result=await p.evaluate(rows=>{
    show(rows);
    return [...document.querySelectorAll('.fui-Field')].map(el=>{
     const base=el.getBoundingClientRect();
     return [base.height,...['.slot','.fui-Field__validationMessage','.fui-Field__hint','.fui-Field__validationMessageIcon'].flatMap(sel=>{
      const r=el.querySelector(sel).getBoundingClientRect();
      return [r.x-base.x,r.y-base.y,r.width];
     })];
    });
   },batch);
   batch.forEach((c,i)=>c.dom=result[i]);
  }
 }finally{await browser.close()}
}
function native(){
 const file=path.resolve(__dirname,'../base/field.slint');
 const source=fs.readFileSync(file,'utf8').replace('    caption := RLabel {',`
    out property <[float]> bounds:[self.height/1px,slot.x/1px,slot.y/1px,slot.width/1px,
     (msg.x - (self.rtl?0px:icon-space))/1px,msg.y/1px,(msg.width+icon-space)/1px,
     note.x/1px,note.y/1px,note.width/1px,status-icon.x/1px,status-icon.y/1px,status-icon.width/1px];
    caption := RLabel {`)+`
 export component Probe inherits Window {
  in property <FieldSize> size;
  in property <bool> rtl;
  in property <bool> horizontal;
  in property <string> label;
  in property <bool> present;
  in property <bool> required;
  in property <int> minimum;
  in property <int> span;
  field:=RField {
   width:root.span*1px; height:self.preferred-height; control-min-width:root.minimum<0 ? input.natural-width : root.minimum*1px;
   size:root.size; rtl:root.rtl; horizontal:root.horizontal; required:root.required;
   label:root.label; label-slot:root.present; message:"Check"; hint:"Hint";
   input := RInput {size:root.size; rtl:root.rtl; visible:root.minimum<0;}
  }
  out property <[float]> bounds:field.bounds;
 }`;
 const ui=new (require('slint-ui').loadSource(source,file,{style:'fluent',quiet:true}).Probe)();
 const errors=[];
 for(const c of cases){
  for(const k of ['size','rtl','horizontal','label','required','minimum'])ui[k]=c[k]??'';
  ui.span=c.width;ui.present=c.label!==undefined;
  const bounds=ui.bounds;
  c.native=Array.from({length:bounds.rowCount()},(_,i)=>bounds.rowData(i));
  assert.equal(c.dom.length,13);
  assert.equal(c.native.length,c.dom.length);
  assert.ok([...c.dom,...c.native].every(Number.isFinite));
  if(c.dom.some((v,i)=>Math.abs(c.native[i]-v)>0.001))errors.push(c);
 }
 fs.writeFileSync(path.resolve(__dirname,'../.local/field-grid.json'),JSON.stringify(cases));
 console.log(cases.length,'Field grids',errors.length,'differences');
 assert.equal(cases.length,1296);
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,2)));
}
trace().then(native).catch(e=>{console.error(String(e).slice(0,900));process.exitCode=1});
