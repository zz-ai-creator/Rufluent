const assert=require('node:assert/strict');
const path=require('node:path');
const {chromium}=require('playwright-core');
const compile=require('../tools/provider.cjs');
const src=compile(`
 import {RProgressBar as Meter,ProgressColor} from "../base/progress.slint";
 import {RField,ValidationState} from "../base/field.slint";
 component Nested inherits Rectangle {
  bar := Meter { value:0.5; description:"Extra"; }
  out property <string> summary:bar.label+"|"+bar.effective-description;
  out property <ProgressColor> tone:bar.tone;
 }
 export component Test inherits Window {
  in property <int> state;
  in property <bool> rtl;
  in property <bool> reduced;
  still := Meter { width:200px; indeterminate-motion:false; rtl:root.rtl; reduced-motion:root.reduced; }
  out property <length> origin:still.segment-origin;
  out property <length> extent:still.segment-width;
  in property <float> amount;
  in property <float> maximum;
  RField {
   label:"Upload"; message:"Status"; hint:"Details";
   validation:[ValidationState.none,ValidationState.error,ValidationState.warning,ValidationState.success][root.state];
   direct := Meter { value:root.amount; maximum:root.maximum; }
   child := Nested {}
   manual := Meter { tone:brand; label:"Override"; indeterminate:false; }
   pending := Meter {}
  }
  out property <bool> valid:pending.indeterminate && pending.value-text=="" && !direct.indeterminate &&
    !manual.indeterminate && manual.tone==ProgressColor.brand && manual.label=="Override" &&
    child.tone==direct.tone && child.summary=="Upload|Status Details Extra" &&
    direct.label=="Upload" && direct.effective-description=="Status Details";
  out property <float> upper:direct.limit;
  out property <string> current:direct.value-text;
  out property <color> ink:direct.ink;
 }`);
const {Test}=require('slint-ui').loadSource(src,path.join(__dirname,'progress-context.slint'),{quiet:true,style:'fluent'});
const ui=new Test();
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,ProgressBar,Field} from '@fluentui/react-components';
 const slots=createRoot(document.querySelector('#slots'));
 window.slots=rtl=>flushSync(()=>slots.render(
  <FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <ProgressBar style={{width:200}} indeterminateMotion={null}/>
  </FluentProvider>));
 const root=createRoot(document.querySelector('#root'));
 window.renderCase=({state,value,max})=>flushSync(()=>root.render(
  <FluentProvider theme={webLightTheme}>
   <Field validationState={state} label="Upload" validationMessage="Status" hint="Details">
    <ProgressBar value={value} max={max}/>
   </Field>
   <ProgressBar/>
  </FluentProvider>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<!doctype html><div id="root"></div><div id="slots"></div>');
  await page.addScriptTag({content:code});
  let count=0;
  for(const [state,name] of ['none','error','warning','success'].entries()){
   for(const maximum of [-1,0,1,100])for(const amount of [-1,0,0.5,1,50,200]){
    Object.assign(ui,{state,maximum,amount});
    const ref=await page.evaluate(data=>{
     window.renderCase(data);
     const [bar,pending]=document.querySelectorAll('[role="progressbar"]');
     const read=key=>bar.getAttribute('aria-'+key).split(' ').map(id=>document.getElementById(id).textContent).join(' ');
     return [bar.getAttribute('aria-valuenow'),Number(bar.getAttribute('aria-valuemax')),
       getComputedStyle(bar.firstElementChild).backgroundColor,read('labelledby'),read('describedby'),
       pending.hasAttribute('aria-valuenow')];
    },{state:name,max:maximum,value:amount});
    assert.ok(ui.valid);
    const c=ui.ink.color;
    assert.deepEqual([ui.current,ui.upper,`rgb(${c.red}, ${c.green}, ${c.blue})`,'Upload','Status Details',false],ref);
    count++;
   }
  }
  for(const reduced of [false,true])for(const rtl of [false,true]){
   Object.assign(ui,{reduced,rtl});
   await page.emulateMedia({reducedMotion:reduced?'reduce':'no-preference'});
   const geometry=await page.evaluate(rtl=>{
    window.slots(rtl);
    const [still]=document.querySelectorAll('#slots [role="progressbar"]');
    const box=still.firstElementChild.getBoundingClientRect();
    return [box.x-still.getBoundingClientRect().x,box.width,still.getAnimations({subtree:true}).length];
   },rtl);
   assert.deepEqual([ui.origin,ui.extent,0],geometry);
  }
  console.log('Motion slot suppression passed in both directions and motion modes');
  console.log(count,'React progress ranges, field tones, labels and descriptions passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
