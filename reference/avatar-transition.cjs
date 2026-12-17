const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0');
const dir=path.resolve(__dirname,'../.local/avatar-transition');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Avatar,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.querySelector('#root'));
 window.show=(active,size,activeAppearance)=>flushSync(()=>root.render(
 <FluentProvider theme={webLightTheme}><Avatar name="Ada" {...{size,active,activeAppearance}}/></FluentProvider>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  const groups=[];
  for(const reduced of [false,true]){
   await page.emulateMedia({reducedMotion:reduced?'reduce':'no-preference'});
   for(const size of [32,56,96])for(const effect of ['ring','shadow','ring-shadow']){
    const rows=await page.evaluate(({size,effect,reduced})=>{
     show('inactive',size,effect);
     const el=document.querySelector('.fui-Avatar');
     const pseudo=effect==='shadow'?'::after':'::before';
     const style=()=>getComputedStyle(el,pseudo);
     const measure=()=>{
      const s=getComputedStyle(el);
      return [new DOMMatrix(s.transform==='none'?'':s.transform).a,+s.opacity,+style().opacity,-parseFloat(style().marginTop)];
     };
     measure();
     for(const a of document.getAnimations())a.finish();
     const rows=[];
     const steps=reduced?[100,100]:[500,500,40,20,200,500,500,180,120,500];
     for(const [index,end] of steps.entries()){
      const active=index%2===0;
      measure();
      show(active?'active':'inactive',size,effect);
      measure();
      const animations=document.getAnimations();
      for(const a of animations)a.pause();
      const times=reduced?[1,100]:index<2?[0,40,80,120,200,300,400,480,500]:
       [...new Set([0,10,20,40,80,120,180,200,300,400,500,end].filter(t=>t<=end))];
      for(const ms of times){
       for(const a of animations)a.currentTime=ms;
       rows.push({active,ms,index,values:measure()});
      }
      if(end===500||reduced)for(const a of animations)a.finish();
     }
     const changes=[];
     for(const [state,appearance] of [
       ['unset',effect],['active',effect],['unset',effect],['inactive',effect],['active',effect],
       ['active','shadow'],['active','ring-shadow'],['active','shadow'],
       ['active','ring-shadow'],['active','ring'],['active','ring-shadow'],['active','shadow'],['unset','shadow']
     ]){
      show(state,size,appearance);
      measure();
      const animations=document.getAnimations();
      for(const a of animations)a.pause();
      const frames=[];
      for(const ms of reduced?[1,100]:[0,40,100,250,400,500]){
       for(const a of animations)a.currentTime=ms;
       const values=measure();
       const before=getComputedStyle(el,'::before'),after=getComputedStyle(el,'::after');
       const ring=before.content!=='none',shadow=after.content!=='none';
       const layer=ring?before:after;
       values[2]=ring||shadow?+layer.opacity:0;
       values[3]=ring||shadow?-parseFloat(layer.marginTop):0;
       frames.push({ms,values,ring,shadow,shadowOutset:shadow?-parseFloat(after.marginTop):0});
      }
      changes.push({state,appearance,frames});
      for(const a of animations)a.finish();
     }
     return {rows,changes};
    },{size,effect,reduced});
    groups.push({size,effect,reduced,...rows});
   }
  }
  fs.writeFileSync(path.join(dir,'react.json'),JSON.stringify(groups));
  console.log(groups.length,'React avatar transition sequences');
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
