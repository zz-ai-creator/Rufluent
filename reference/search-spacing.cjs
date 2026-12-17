const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
async function run(){
 const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {SearchBox,FluentProvider} from '@fluentui/react-components';
 import {themes} from './gallery-themes.js';
 const root=createRoot(document.getElementById('root'));
 window.measure=(cases)=>cases.map(({theme,size,rtl,icon,dismiss,after},i)=>{
  flushSync(()=>root.render(<FluentProvider theme={themes[theme]} dir={rtl?'rtl':'ltr'}>
   <SearchBox key={i} size={size} contentBefore={icon?undefined:null} dismiss={dismiss?undefined:null}
    contentAfter={after?<span id="suffix">kg</span>:undefined} style={{width:236}}/>
  </FluentProvider>));
  const el=document.querySelector('input'),box=el.parentElement;
  function gaps(){
   const b=box.getBoundingClientRect(),r=el.getBoundingClientRect(),style=getComputedStyle(el);
   const pair=[r.left-b.left+parseFloat(style.paddingLeft),b.right-r.right+parseFloat(style.paddingRight)];
   if(rtl)pair.reverse();
   if(after&&el===document.activeElement)pair[1]-=document.querySelector('#suffix').getBoundingClientRect().width;
   return pair;
  }
  const rest=gaps();flushSync(()=>el.focus());return [...rest,...gaps()];
 });
 `},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
 const cases=[];
 for(const theme of [0,1,2,3,4,5,6,7,8])for(const size of ['small','medium','large'])for(const rtl of [false,true])
 for(const icon of [true,false])for(const dismiss of [true,false])for(const after of [true,false])
  cases.push({theme,size,rtl,icon,dismiss,after});
 const browser=await chromium.launch({channel:'chrome'});
 let expected;
 try{
  const page=await browser.newPage();
  await page.setContent('<div id="root"></div>');
  await page.addScriptTag({content:code});
  expected=await page.evaluate(c=>window.measure(c),cases);
 }finally{await browser.close()}
 process.env.SLINT_BACKEND='winit-skia-software';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/search.slint');
 const source=fs.readFileSync(file,'utf8').replace('export component RSearchBox inherits Rectangle {',`component RSearchBox inherits Rectangle {
  out property <float> first:(inset+leading)/1px;
  out property <float> last:(inset+trailing - (focused && after!="" ? suffix.preferred-width : 0px))/1px;`);
 const Probe=slint.loadSource(source+`
 export component Probe inherits Window {
  width:236px;height:40px;
  in property <int> theme;in property <int> scale;
  in property <bool> rtl;in property <bool> leading;in property <bool> dismiss;in property <bool> after;
  out property <float> first:box.first;out property <float> last:box.last;
  public function activate(){box.focus();}
  box:=RSearchBox { width:236px; theme-index:root.theme; rtl:root.rtl; show-icon:root.leading;
   size:root.scale==0 ? small : root.scale==1 ? medium : large;
   dismissible:root.dismiss;after:root.after ? "kg" : ""; }
 }`,file,{style:'fluent',quiet:true}).Probe;
 const errors=[];
 for(const [i,{size,icon,...props}] of cases.entries()){
  const ui=new Probe({...props,leading:icon,scale:['small','medium','large'].indexOf(size)});
  const rest=[ui.first,ui.last];ui.window.dispatchEvent({type:'window-active-changed',active:true});ui.activate();
  const actual=[...rest,ui.first,ui.last];ui.hide();
  if(actual.some((v,j)=>!Number.isFinite(v-expected[i][j])||Math.abs(v-expected[i][j])>0.05))errors.push([cases[i],actual,expected[i]]);
 }
 console.log(cases.length,'search spacing cases',errors.length,'differences');
 assert.equal(errors.length,0,JSON.stringify(errors.slice(0,4)));
}
run().catch(e=>{console.error(e);process.exitCode=1});
