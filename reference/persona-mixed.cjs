const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/persona-mixed');
fs.mkdirSync(dir,{recursive:true});
const compile=require('../tools/provider.cjs'),{execFileSync}=require('node:child_process');
const locales=['en-US','zh-CN','ja-JP','ko-KR'];
const cases=locales.flatMap((locale,lang)=>[
 ['Ada Lovelace','Design 设计 2026','東京 Tokyo 42','Studio'],
 ['東京 Tokyo 42','Design lead','Studio','Design 设计 2026'],
 ['Design 设计 2026','東京 Tokyo 42','Ada Lovelace','London']
].map(text=>({lang,locale,text,width:220,size:'medium',compact:true,pos:'after'})));
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Persona,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=cases=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>
  {cases.map(({lang,text,compact,size,pos,width},i)=><Persona lang={cases[i].locale} key={i} size={size} textPosition={pos}
   style={{width,position:"absolute",top:i*80,left:0}} presenceOnly={compact} presence={{status:'available'}}
   name={text[0]} secondaryText={text[1]} tertiaryText={text[2]} quaternaryText={text[3]}/>)}
 </FluentProvider>));
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function run(){
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const page=await browser.newPage({viewport:{width:220,height:80*cases.length}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  const slots=await page.evaluate(async data=>{
   show(data);await document.fonts.ready;
   return [...document.querySelectorAll('.fui-Persona')].map(el=>
    ['primaryText','secondaryText','tertiaryText','quaternaryText'].map(key=>{
     const node=el.querySelector('.fui-Persona__'+key);
     const {x,y,height}=node.getBoundingClientRect();
     return {x,y,height,text:node.textContent};
    }));
  },cases);
  assert.equal(slots.length,cases.length);
  slots.forEach((row,i)=>assert.deepEqual(row.map(r=>r.text),cases[i].text));
  fs.writeFileSync(path.join(dir,'slots.json'),JSON.stringify(slots));
  await page.screenshot({path:path.join(dir,'chrome.png')});
 }finally{await browser.close()}
 const src=compile(`
 import { RPersona as Card } from "../../base/persona.slint";
 import { RFluentProvider } from "../../base/provider.slint";
 export component Demo inherits Window {
   width: 220px; height: ${80*cases.length}px; background: #fff;
   ${cases.map(({locale,text},i)=>`
   RFluentProvider {
      y: ${i*80}px; width: 220px; height: 80px; lang: "${locale}";
      Card {
        x: 0px; y: 0px; width: 220px; height: self.preferred-height; presence-only: true; presence: true;
        ${i%3===2?'name: "Hidden 隐藏"; primary-text':'name'}: "${text[0]}";
        secondary-text: "${text[1]}"; tertiary-text: "${text[2]}"; quaternary-text: "${text[3]}";
      }
   }`).join('\n')}
 }`);
 const segments=[...src.matchAll(/(?:primary|secondary|tertiary|quaternary)-runs:\s*self\.(?:primary|secondary|tertiary|quaternary)-text == "(?:[^"\\]|\\.)*" \? \[([^\]]+)\]/g)];
 assert.equal(segments.filter(m=>/kind:[1-6]/.test(m[1])).length,24);
 assert.equal(segments.filter(m=>!(/kind:[1-6]/.test(m[1]))).length,12);
 assert.ok(!src.includes('value:"Hidden '));
 assert.ok(!compile('component Test inherits Rectangle { RPersona { name:"ABC 中文"; font-family:"Verdana"; } }').includes('primary-runs:'));
 fs.writeFileSync(path.join(dir,'demo.slint'),src);
 execFileSync(process.env.SLINT_VIEWER||path.resolve(dir,'../bin/slint-viewer.exe'),
  ['--edition','1.19','--style','fluent','--backend','winit-skia-software','--screenshot','native.png','demo.slint'],
  {cwd:dir,env:{...process.env,SLINT_SCALE_FACTOR:'1'}});
 execFileSync('python',[path.resolve(__dirname,'persona-mixed.py')],{cwd:dir,stdio:'inherit'});
 if(process.argv.includes('--pixels'))assert.ok(JSON.parse(fs.readFileSync(path.join(dir,'scores.json'),'utf8')).every(r=>r.mae<10));
}
run().catch(e=>{console.error(e);process.exitCode=1});
