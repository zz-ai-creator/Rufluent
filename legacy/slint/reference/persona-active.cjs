const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/persona-active');
fs.mkdirSync(dir,{recursive:true});
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0');
const sizes=['extra-small','small','medium','large','extra-large','huge'];
const modes=['unset','inactive','ring','shadow','ring-shadow'];
const cases=[false,true].flatMap(presence=>modes.flatMap((mode,row)=>sizes.map((size,col)=>({
 presence,size,active:row<2?mode:'active',appearance:row<2?'ring':mode,x:col*144+24,y:(row+(presence?5:0))*104+20
}))));
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,Persona,webLightTheme} from '@fluentui/react-components';
 createRoot(document.querySelector('#root')).render(<FluentProvider theme={webLightTheme}>
 {(${JSON.stringify(cases)}).map(({size,active,appearance,x,y,presence},i)=>
 <Persona key={i} name="Ada" presence={presence?{status:"available"}:undefined} size={size} avatar={{initials:"A",active,activeAppearance:appearance}}
 style={{position:"absolute",left:x,top:y,width:112}}/>)}
 </FluentProvider>);
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:864,height:1040},reducedMotion:'reduce'});
  await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div></body>');
  await page.addScriptTag({content:code});
  await page.waitForSelector('.fui-Avatar');
  await page.evaluate(async()=>{await document.fonts.ready;for(const a of document.getAnimations())a.finish()});
  const boxes=await page.locator('.fui-Avatar').evaluateAll(nodes=>nodes.map(n=>[n.offsetWidth,n.offsetHeight]));
  assert.equal(boxes.length,cases.length);
  cases.forEach((c,i)=>assert.deepEqual(boxes[i],Array(2).fill([20,28,32,36,40,56][i%6])));
  await page.screenshot({path:path.join(dir,'react.png')});
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'native.slint'),`
 import { RPersona } from "../../base/persona.slint";
 export component Sample inherits Window {
  width:864px; height:1040px; background:white;
  ${cases.map(c=>`RPersona { x:${c.x}px; y:${c.y}px; width:112px; height:self.preferred-height;
   name:"Ada"; presence:${c.presence}; status:available; initials:"A"; size:${c.size}; avatar-active:${c.active}; avatar-active-appearance:${c.appearance}; }`).join('\n')}
 }`);
})().catch(error=>{console.error(error);process.exitCode=1});
