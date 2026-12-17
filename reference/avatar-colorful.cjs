const path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core'),slint=require('slint-ui');
const compile=require('../tools/provider.cjs');
assert.equal(require('./node_modules/@fluentui/react-components/package.json').version,'9.75.0');
const ids=new Map();
for(let n=0;n<10000&&ids.size<30;n++){
 const id='member-'+n;
 ids.set(compile.avatarColorSlot(id),id);
}
assert.equal(ids.size,30);
const users=[...ids.values(),'','测试_用户','𠀀🚀'].map(id=>({name:'Ada Lovelace',id}));
users.push({name:'Ada Lovelace'},{name:'Grace Hopper'});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,Avatar,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme} from '@fluentui/react-components';
 const root=createRoot(document.querySelector('#root'));
 const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme];
 window.show=(theme,users)=>flushSync(()=>root.render(<FluentProvider theme={themes[theme]}>
 {users.map(({name,id},i)=><Avatar key={i} name={name} idForColor={id} color="colorful" active="active"/>)}
 </FluentProvider>));
`},bundle:true,write:false,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
const sample=compile(`
 import {RAvatar} from "../base/avatar.slint";
 import {RPersona} from "../base/persona.slint";
 import {AvatarTokens} from "../tokens/avatar.slint";
 export component Test inherits Window {
  in property <int> theme;
  ${users.map(({name,id},i)=>`a${i} := ${i%2?'RAvatar':'RPersona'} {theme-index:root.theme; name:"${name}"; tone:colorful; ${id===undefined?'':'id-for-color:'+JSON.stringify(id)+';'}}`).join('\n')}
  out property <[color]> colors:[${users.flatMap((_,i)=>['fill','ink','ring'].map(channel=>
   'AvatarTokens.scoped(a'+i+'.resolved-tone,root.theme).'+channel)).join(',')}];
  public function rename(){a0.name="New name";}
 }`);
const {Test}=slint.loadSource(sample,path.join(__dirname,'avatar-colorful.slint'),{style:'fluent',quiet:true});
const ui=new Test();
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage();
  await page.setContent('<!doctype html><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const theme of [0,1,2,3,4,5,6,0]){
   ui.theme=theme;
   const expected=await page.evaluate(({theme,users})=>{
    window.show(theme,users);
    return [...document.querySelectorAll('.fui-Avatar')].flatMap(node=>{
     const s=getComputedStyle(node.querySelector('.fui-Avatar__initials'));
     return [s.backgroundColor,s.color,getComputedStyle(node,'::before').borderTopColor];
    });
   },{theme,users});
   const read=()=>Array.from(ui.colors,({color:c})=>'rgb('+[c.red,c.green,c.blue].join(', ')+')');
   assert.equal(expected.length,users.length*3);
   assert.deepEqual(read(),expected);
   ui.rename();
   assert.deepEqual(read(),expected);
  }
  console.log('35 identities, 30 palette slots, seven themes, reset and stable-ID rename passed');
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exitCode=1});
