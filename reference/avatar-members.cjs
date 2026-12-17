const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/avatar-members');
fs.mkdirSync(dir,{recursive:true});
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0');
const cases=[false,true].flatMap(rtl=>[24,32,56].flatMap((size,row)=>
 ['spread','stack','pie'].map((layout,col)=>({rtl,size,layout,x:256*col+12,y:80*(row+3*Number(rtl))+12}))));
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,AvatarGroup,AvatarGroupItem,AvatarGroupPopover,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme} from '@fluentui/react-components';
 const theme=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme][window.themeIndex];
 document.body.style.background=theme.colorNeutralBackground1;
 createRoot(document.querySelector('#root')).render(<>
 {(${JSON.stringify(cases)}).map(({size,layout,x,y,rtl},i)=>
 <FluentProvider key={i} dir={rtl?'rtl':'ltr'} theme={theme}>
 <AvatarGroup layout={layout} size={size} style={{position:"absolute",left:x,top:y}}>
 <AvatarGroupItem name="Ada Lovelace"/>
 <AvatarGroupItem name="Grace Hopper" avatar={{idForColor:"member-7"}}/>
 <AvatarGroupItem name="Alan Turing" avatar={{color:"neutral",initials:"X"}}/>
 {layout==="pie" && <AvatarGroupPopover>
 <AvatarGroupItem name="Ada Lovelace"/>
 <AvatarGroupItem name="Grace Hopper" avatar={{idForColor:"member-7"}}/>
 <AvatarGroupItem name="Alan Turing" avatar={{color:"neutral",initials:"X"}}/>
 </AvatarGroupPopover>}
 </AvatarGroup></FluentProvider>)}</>);
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  for(const scale of [1,1.25,1.5])for(let index=0;index<7;index++){
  const page=await browser.newPage({deviceScaleFactor:scale,viewport:{width:768,height:480},reducedMotion:'reduce'});
  await page.setContent('<!doctype html><body style="margin:0"><div id="root"></div></body>');
  await page.evaluate(i=>window.themeIndex=i,index);
  await page.addScriptTag({content:code});
  await page.waitForSelector('.fui-Avatar');
  await page.evaluate(async()=>{await document.fonts.ready;for(const a of document.getAnimations())a.finish()});
  assert.equal(await page.locator('.fui-Avatar').count(),3*cases.length);
  const boxes=await page.locator('.fui-AvatarGroup').evaluateAll(nodes=>nodes.map(n=>n.getBoundingClientRect().width));
  fs.writeFileSync(path.join(dir,`cases-${scale}-${index}.json`),JSON.stringify(cases.map((c,i)=>({...c,width:boxes[i]}))));
  await page.screenshot({path:path.join(dir,`react-${scale}-${index}.png`)});
  await page.close();
  }
 }finally{await browser.close()}
 const compile=require('../tools/provider.cjs');
 fs.writeFileSync(path.join(dir,"native.slint"),compile(`
 import { Scoped } from "../../tokens/scoped.slint";
 import { RAvatarGroup } from "../../base/avatar.slint";
 export component Sample inherits Window {
  in property <int> theme; width:768px; height:480px; background:Scoped.color-neutral-background1(root.theme);
  ${cases.map(c=>`RAvatarGroup { theme-index:root.theme; x:${c.x}px; y:${c.y}px; width:self.preferred-width; height:self.preferred-height;
   rtl:${c.rtl}; size:${c.size}; spread:${c.layout==='spread'}; pie:${c.layout==='pie'};
   members:[{name:"Ada Lovelace"},{name:"Grace Hopper",id-for-color:"member-7"},
            {name:"Alan Turing",tone:neutral,initials:"X"}]; }`).join('\n')}
 }`));
})().catch(error=>{console.error(error);process.exitCode=1});
