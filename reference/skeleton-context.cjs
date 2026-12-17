const assert=require('node:assert/strict');
const path=require('node:path');
const {chromium}=require('playwright-core');
const compile=require('../tools/provider.cjs');
const names=['direct','wrapped','inner','override','reset','outside'];
const summary=id=>`${id}.size+"|"+(${id}.shape == circle ? "circle" : ${id}.shape == square ? "square" : "rectangle")+"|"+(${id}.animation == pulse ? "pulse" : "wave")+"|"+(${id}.translucent ? "translucent" : "opaque")`;
const source=compile(`
 import {RSkeleton as Group,RSkeletonContextProvider as Provider,RSkeletonItem as Bone} from "../base/skeleton.slint";
 component Leaf inherits Rectangle {
  child := Bone {}
  out property <string> summary:${summary('child')};
 }
 component Wrapper inherits Rectangle {
  leaf := Leaf {}
  out property <string> summary:leaf.summary;
 }
 export component Probe inherits Window {
  in property <bool> pulse-mode;
  in property <bool> alpha;
  in property <bool> round-mode;
  in property <int> px;
  other := Provider { size:20; shape:square; rtl:true; theme-index:6; }
  Group {
   explicit := Bone {context:other.settings;}
   size:root.px; shape:root.round-mode ? circle : square;
   animation:root.pulse-mode ? pulse : wave; translucent:root.alpha;
   direct := Bone {}
   wrapped := Wrapper {}
   Group {
    inner := Bone {}
    override := Bone {size:12; shape:circle; animation:wave; translucent:false;}
   }
   Provider { reset := Bone {} }
  }
  outside := Wrapper {}
  out property <bool> preserved:explicit.size==20 && explicit.shape==square &&
     explicit.rtl && explicit.theme-index==6 && explicit.animation==wave && !explicit.translucent;
  out property <[string]> values:[${names.map(id=>['wrapped','outside'].includes(id)?id+'.summary':summary(id)).join(',')}];
 }`);
const {Probe}=require('slint-ui').loadSource(source,path.join(__dirname,'skeleton-context.slint'),{quiet:true,style:'fluent'});
const ui=new Probe();
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,ProgressBar,Skeleton,SkeletonItem,SkeletonContextProvider} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.busy=({loading,value,max})=>flushSync(()=>root.render(
  <FluentProvider theme={webLightTheme}>
   <Skeleton aria-label="Initial" aria-busy={loading}><SkeletonItem/></Skeleton>
   <Skeleton aria-label="Default"/>
   <ProgressBar aria-label="Upload" value={value} max={max} aria-describedby="status details extra"/>
   <span id="status">Status</span><span id="details">Details</span><span id="extra">Extra</span>
  </FluentProvider>));
 const Wrapper=()=> <div><SkeletonItem/></div>;
 window.show=props=>flushSync(()=>root.render(
  <FluentProvider theme={webLightTheme}>
   <Skeleton {...props}>
    <SkeletonItem/><Wrapper/>
    <Skeleton>
     <SkeletonItem/>
     <SkeletonItem size={12} shape="circle" animation="wave" appearance="opaque"/>
    </Skeleton>
    <SkeletonContextProvider value={{}}><SkeletonItem/></SkeletonContextProvider>
   </Skeleton>
   <Wrapper/>
   <div id="samples">
    {['opaque','translucent'].map(appearance=>['wave','pulse'].map(animation=>
     <SkeletonItem key={appearance+animation} appearance={appearance} animation={animation}/>))}
   </div>
  </FluentProvider>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  let count=0;
  for(const px of [8,16,24,48,128])for(const round of [true,false])
   for(const pulse of [true,false])for(const alpha of [true,false]){
    Object.assign(ui,{px,round_mode:round,pulse_mode:pulse,alpha});
    const expected=await page.evaluate(props=>{
     window.show(props);
     const styleKey=el=>{
      const c=getComputedStyle(el,'::after');
      return [c.animationDuration,c.backgroundColor,c.backgroundImage,getComputedStyle(el).backgroundColor].join('|');
     };
     const samples=Array.from(document.querySelectorAll('#samples .fui-SkeletonItem'),styleKey);
     if(new Set(samples).size!==4)throw Error(JSON.stringify(samples));
     return Array.from(document.querySelectorAll('.fui-SkeletonItem')).slice(0,6).map(el=>{
      const i=samples.indexOf(styleKey(el));
      if(i<0)throw Error('Unexpected skeleton style');
      return [el.offsetHeight,el.offsetWidth>el.offsetHeight?'rectangle':parseFloat(getComputedStyle(el).borderRadius)>0?'circle':'square',
       i%2?'pulse':'wave',i>=2?'translucent':'opaque'].join('|');
     });
    },{size:px,shape:round?'circle':'square',animation:pulse?'pulse':'wave',appearance:alpha?'translucent':'opaque'});
    assert.ok(ui.preserved);
    assert.deepEqual(Array.from(ui.values),expected);
    count+=expected.length;
   }
  const states=[],ranges=[];
  for(const [step,[value,max]] of [[25,100],[undefined,100],[-1,0],[undefined,1],[130,80],[0,50],[0.5,2]].entries()){
   const loading=step%2===0;
   const [row,range]=await page.evaluate(data=>{
    window.busy(data);
    const bar=document.querySelector('[aria-label="Upload"]');
    const attrs=['min','max','now'].map(key=>bar.getAttribute('aria-value'+key));
    const description=bar.getAttribute('aria-describedby').split(' ').map(id=>document.getElementById(id).textContent).join(' ');
    return [Object.fromEntries(Array.from(document.querySelectorAll('[role="progressbar"]'),
     node=>[node.getAttribute('aria-label'),node.getAttribute('aria-busy')==='true'])),{
      value:attrs.every(v=>v===null)?null:attrs.map(v=>v===null?null:Number(v)),description
    }];
   },{value,max,loading});
   assert.deepEqual(row,{Initial:loading,Default:true,Upload:false});
   assert.equal(range.value===null,value===undefined);
   states.push(row);
   ranges.push(range);
  }
  if(process.argv.includes('--uia')){
   for(const [name,expected] of Object.entries({states,ranges})){
    const file=path.resolve(__dirname,'../.local/skeleton-uia/'+name+'.json');
    assert.deepEqual(JSON.parse(require('node:fs').readFileSync(file,'utf8')),expected);
   }
   console.log('Windows UIA matched React for 21 busy states and seven progress updates');
  }
  console.log(count,'React skeleton context, wrapper, reset and override comparisons passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
