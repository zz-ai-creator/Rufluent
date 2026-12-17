const {chromium}=require('playwright-core');
const assert=require('node:assert/strict');
const path=require('node:path');
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Button,Spinner,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.renderButtons=cases=>flushSync(()=>root.render(<>
 {cases.map(({size,rtl,after,spinner,label},i)=>
  <FluentProvider key={i} dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
   <Button size={size} iconPosition={after?'after':'before'}
    icon={<Spinner size={spinner}/>}>{label||undefined}</Button>
  </FluentProvider>)}
 </>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  const cases=[];
  for(const rtl of [false,true])for(const after of [false,true])
   for(const label of ['Saving changes',''])for(const size of ['small','medium','large'])
    for(const spinner of ['extra-tiny','tiny','extra-small',undefined])cases.push({size,rtl,after,spinner,label});
  const boxes=await page.evaluate(cases=>{
   window.renderButtons(cases);
   return Array.from(document.querySelectorAll('button'),el=>{
    const b=el.getBoundingClientRect(),i=el.querySelector('.fui-Button__icon').getBoundingClientRect(),
      s=el.querySelector('.fui-Spinner__spinner').getBoundingClientRect();
    return [b.width,b.height,i.x-b.x,i.y-b.y,i.width,i.height,s.x-b.x,s.y-b.y,s.width,s.height];
   });
  },cases);
  const {Probe}=require('slint-ui').loadSource(`
   import {RFluentButton,ButtonSize} from "../base/fluent-buttons.slint";
   import {RSpinner,SpinnerSize} from "../base/spinner.slint";
   export component Probe inherits Window {
    in property <bool> rtl;
    in property <bool> after;
    in property <int> size;
    in property <int> spinner;
    in property <string> label;
    button := RFluentButton {
     width:self.preferred-width; height:self.preferred-height;
     size:[ButtonSize.small,ButtonSize.medium,ButtonSize.large][root.size];
     rtl:root.rtl; label:root.label; icon-slot:true; icon-after:root.after;
     ring := RSpinner {
      size:[SpinnerSize.extra-tiny,SpinnerSize.tiny,SpinnerSize.extra-small,SpinnerSize.medium][root.spinner];
      width:self.diameter; height:self.diameter; running:false;
     }
    }
    out property <[length]> metrics:[button.width,button.height,button.icon-x,button.icon-y,
      button.icon-extent,button.icon-extent,ring.absolute-position.x - button.absolute-position.x,
      ring.absolute-position.y - button.absolute-position.y,ring.width,ring.height];
   }`,path.join(__dirname,'button-spinner.slint'),{quiet:true,style:'fluent'});
  const ui=new Probe();
  let max=0;
  assert.equal(boxes.length,cases.length);
  for(const [index,c] of cases.entries()){
   Object.assign(ui,{rtl:c.rtl,after:c.after,label:c.label,size:Math.floor(index/4)%3,spinner:index%4});
   const actual=Array.from(ui.metrics);
   const error=Math.max(...actual.map((v,i)=>Math.abs(v-boxes[index][i])));
   max=Math.max(max,error);
   assert.ok(error<=1,JSON.stringify({c,actual,expected:boxes[index],error}));
  }
  console.log(cases.length,'button and spinner layouts passed, maximum difference',max);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
