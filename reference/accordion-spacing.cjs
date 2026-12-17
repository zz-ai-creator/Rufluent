const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
async function run(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Accordion,AccordionItem,AccordionHeader,FluentProvider} from '@fluentui/react-components';
 import {themes} from './gallery-themes.js';
 const root=createRoot(document.getElementById('root'));
 window.measure=cases=>cases.map(({theme,size,rtl,icon,end},i)=>{
  flushSync(()=>root.render(<FluentProvider theme={themes[theme]} dir={rtl?'rtl':'ltr'}>
   <Accordion key={i}><AccordionItem value="item">
    <AccordionHeader inline size={size} icon={icon?<svg width="20" height="20"/>:undefined}
     expandIconPosition={end?'end':'start'}><span id="label">Settings</span></AccordionHeader>
   </AccordionItem></Accordion>
  </FluentProvider>));
  const b=document.querySelector('button').getBoundingClientRect(),r=document.querySelector('#label').getBoundingClientRect();
  return [r.left-b.left,b.right-r.right];
 });
 `},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const cases=[];
 for(const theme of [0,1,2,3,4,5,6,7,8])for(const size of ['small','medium','large','extra-large'])for(const rtl of [false,true])
 for(const icon of [true,false])for(const end of [true,false])
  cases.push({theme,size,rtl,icon,end});
 const browser=await chromium.launch({channel:'chrome'});
 let expected;
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  expected=await page.evaluate(c=>window.measure(c),cases);
 }finally{await browser.close()}
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/accordion.slint');
 const source=fs.readFileSync(file,'utf8').replace('export component RAccordionHeader inherits Rectangle {',`export component RAccordionHeader inherits Rectangle {
  out property <float> first:caption.x/1px;
  out property <float> last:(self.width - caption.x - caption.width)/1px;`);
 const Probe=slint.loadSource(source+`
 export component Probe inherits Window {
  width:236px;height:44px;
  in property <int> theme;in property <int> scale;
  in property <image> empty-image;in property <bool> rtl;in property <bool> leading;in property <bool> end;
  out property <float> first:box.first;out property <float> last:box.last;
  box:=RAccordionHeader { width:236px; theme-index:root.theme; rtl:root.rtl;
   entry:{label:"Settings",end:root.end,inline:true,
    icon:root.leading ? @image-url("../icons/fluent/Save20Regular.svg") : root.empty-image,
    size:root.scale==0 ? AccordionSize.small : root.scale==1 ? AccordionSize.medium :
     root.scale==2 ? AccordionSize.large : AccordionSize.extra-large}; }
 }`,file,{style:'fluent',quiet:true}).Probe;
 const errors=[];
 for(const [i,{size,icon,...props}] of cases.entries()){
  const ui=new Probe({...props,leading:icon,scale:['small','medium','large','extra-large'].indexOf(size)});
  const actual=[ui.first,ui.last];ui.hide();
  if(actual.some((v,j)=>!Number.isFinite(v-expected[i][j])||Math.abs(v-expected[i][j])>0.05))errors.push([cases[i],actual,expected[i]]);
 }
 console.log(cases.length,'accordion spacing cases',errors.length,'differences');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,4)));
}
run().catch(e=>{console.error(e);process.exitCode=1});
