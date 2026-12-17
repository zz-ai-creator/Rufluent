const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const wordDrag=process.argv.includes('--word-drag');
const shift=process.argv.includes('--shift');
const twice=process.argv.includes('--double');
const words=process.argv.includes('--words');
const phrases=process.argv.includes('--phrases');
if(phrases)assert.ok(twice,'Use --phrases with --double');
const samples=wordDrag?['one two three','中文测试文字','אחד שתיים שלוש']:phrases?['hello world','自然语言处理','שלום עולם']:['abcdefghij','中文测试文字','אבגדהוזחט'];
assert.ok([twice,shift,wordDrag].filter(Boolean).length<=1);
const dir=path.resolve(__dirname,wordDrag?'../.local/input-word-drag':phrases?'../.local/input-phrases':twice?'../.local/input-double':shift?'../.local/input-shift':'../.local/input-drag');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {FluentProvider,webLightTheme,Input} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=({id,rtl,value,locked})=>flushSync(()=>root.render(
   <FluentProvider key={id} theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
    <Input style={{position:'absolute',left:20,top:20,width:280}} defaultValue={value} readOnly={locked}/>
   </FluentProvider>));
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function capture(){
 const browser=await chromium.launch({channel:'chrome'}),cases=[];
 try{
  const page=await browser.newPage({viewport:{width:320,height:80}});
  await page.setContent('<body style="margin:0"><div id="root"></div>');
  await page.addScriptTag({content:code});
  for(const rtl of [false,true])for(const locked of [false,true])for(const value of samples)for(const [a,b] of (wordDrag?[[.13,.4],[.13,.55],[.13,.5],[.5,.13],[.5,.87],[.87,.5],[.13,.87],[.87,.13]]:twice?[[.2,.2],[.8,.8],[-1,-1],[2,2]]:[[.2,.8],[.8,.2],[-1,.4],[2,.6],[.4,-1],[.6,2],[-1,2],[2,-1],[-1,-1],[2,2]])){
   const c={id:cases.length,rtl,locked,value,a,b,family:/\p{Script=Han}/u.test(value)?'Microsoft YaHei':'Segoe UI'};
   c.points=await page.evaluate(o=>{
    show(o);
    const input=document.querySelector('input'),r=input.getBoundingClientRect(),s=getComputedStyle(input);
    const ctx=document.createElement('canvas').getContext('2d');ctx.font=s.font;
    const w=ctx.measureText(input.value).width,l=r.left+parseFloat(s.paddingLeft),h=r.right-parseFloat(s.paddingRight);
    return [o.a,o.b].map(t=>Math.round(t<0?l+1:t>1?h-1:(o.rtl?h-w:l)+w*t));
   },c);
   const [x,y]=c.points;
   if(wordDrag){
    await page.mouse.click(x,36);
    await page.mouse.down({clickCount:2});
    c.during=[];c.directions=[];
    for(let n=0;n<=6;n++){
     if(n)await page.mouse.move(Math.round(x+(y-x)*n/6),36);
     c.during.push(await page.evaluate(()=>{
      const i=document.querySelector('input');
      return [i.selectionStart,i.selectionEnd].map(n=>new TextEncoder().encode(i.value.slice(0,n)).length);
     }));
     c.directions.push(await page.locator('input').evaluate(i=>i.selectionDirection));
    }
    await page.mouse.up({clickCount:2});
   }else if(twice)await page.mouse.dblclick(x,36);
   else if(shift){
    await page.mouse.click(x,36);
    if(x===y)await page.waitForTimeout(600);
    await page.keyboard.down('Shift');
    await page.mouse.click(y,36);
    await page.keyboard.up('Shift');
   }else {await page.mouse.move(x,36);await page.mouse.down();await page.mouse.move(y,36,{steps:6});await page.mouse.up();}
   c.range=await page.evaluate(()=>{
    const i=document.querySelector('input');
    return [i.selectionStart,i.selectionEnd].map(n=>new TextEncoder().encode(i.value.slice(0,n)).length);
   });
   await page.keyboard.press('z');
   c.result=await page.locator('input').inputValue();
   cases.push(c);
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'chrome.json'),JSON.stringify(cases));
 return cases;
}
async function run(){
 const cases=process.argv.includes('--native')?JSON.parse(fs.readFileSync(path.join(dir,'chrome.json'),'utf8')):await capture();
 const segments=new Map();
 let settings;
 if(words){
  const {execFileSync}=require('node:child_process');
  const exe=path.join(dir,'words.exe');
  execFileSync('rustc',['--edition','2021',path.resolve(__dirname,'../verify/input-words.rs'),'-o',exe]);
  const values=[...new Set(cases.map(c=>c.value))];
  const lines=execFileSync(exe,values,{encoding:'utf8'}).trim().split(/\r?\n/);
  settings=JSON.parse(lines.shift());
  assert.ok(settings.length===3&&settings.every(n=>Number.isInteger(n)&&n>0));
  fs.writeFileSync(path.join(dir,'click-settings.json'),JSON.stringify(settings));
  values.forEach((v,i)=>{
   const [offsets,ends]=JSON.parse(lines[i]);
   assert.equal(ends.length,offsets.length-1);
   assert.equal(offsets[0],0);assert.equal(offsets.at(-1),Buffer.byteLength(v));
   assert.ok(offsets.every((n,j)=>!j||n>offsets[j-1]));
   segments.set(v,{offsets,ends});
  });
 }
 process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/field.slint');
 // Test-only byte offsets. Production never depends on these private properties.
 const fields=fs.readFileSync(file,'utf8').replace('import { RTextField } from "inputs.slint";','')
 .replace('    forward-focus: edit;', '    out property <int> anchor: edit.anchor; out property <int> caret: edit.caret; forward-focus: edit;');
 const inputs=fs.readFileSync(path.join(path.dirname(file),'inputs.slint'),'utf8').replace(/^import .*$/gm,'')
 .replace('    forward-focus: edit;', '    out property <int> anchor: edit.anchor-position-byte-offset; out property <int> caret: edit.cursor-position-byte-offset; forward-focus: edit;');
 const src=fields.replace('export enum FieldSize',inputs+'\nexport enum FieldSize')+`
 export component Demo inherits Window {
    width: 320px; height: 80px;
    in property <bool> rtl;
    out property <string> shift: Key.Shift;
    in property <bool> locked;
    in property <string> family;
    in property <string> segmented;
    in property <[int]> offsets;
    in property <[int]> ends;
    in-out property <string> value <=> input.value;
    out property <int> anchor: input.anchor;
    out property <int> caret: input.caret;
    input := RInput { x: 20px; y: 20px; width: 280px; height: 32px; segmented-text: root.segmented; word-boundaries: root.offsets; word-ends: root.ends; font-family: root.family; rtl: root.rtl; read-only: root.locked; }
 }`;
 const Demo=slint.loadSource(src,file,{style:'fluent',quiet:true}).Demo;
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),fail=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const c of cases){
   assert.ok(c.family,'Run the Chrome capture before replay');
   c.boundaries=segments.get(c.value)?.offsets||[];
   c.ends=segments.get(c.value)?.ends||[];
   const ui=new Demo({segmented:words?c.value:"",offsets:c.boundaries,ends:c.ends,family:c.family,rtl:c.rtl,locked:c.locked,value:c.value});
   if(settings){
    const clicks=ui.RInputClickSettings;
    [clicks.interval_ms,clicks.width_px,clicks.height_px]=settings;
   }
   if(process.argv.includes('--hidden'))ui.window.dispatchEvent({type:'window-active-changed',active:true});
   else ui.show();
   await wait(40);
   try{
    const send=(type,x)=>ui.window.dispatchEvent({type,position:{x,y:36},button:'left'});
    const [a,b]=c.points;
    send('pointer-moved',a);send('pointer-pressed',a);
    if(wordDrag){
     send('pointer-released',a);
     await wait(30);
     send('pointer-pressed',a);
     c.nativeDirections=[];
     const selection=()=>{
      c.nativeDirections.push(ui.anchor>ui.caret?'backward':'forward');
      return [ui.anchor,ui.caret].sort((a,b)=>a-b);
     };
     c.live=[selection()];
     for(let n=1;n<=6;n++){
      if(process.argv.includes('--paced'))await wait(18);
      send('pointer-moved',Math.round(a+(b-a)*n/6));
      c.live.push(selection());
     }
    }else if(twice){
     send('pointer-released',a);
     send('pointer-pressed',a);
    }else if(shift){
     send('pointer-released',a);
     if(a===b)await wait(600);
     ui.window.dispatchEvent({type:'key-pressed',text:ui.shift});
     await wait(10);
     send('pointer-moved',b);send('pointer-pressed',b);
    }else{
     for(let n=1;n<=6;n++){
      if(process.argv.includes('--paced'))await wait(18);
      send('pointer-moved',Math.round(a+(b-a)*n/6));
     }
    }
    send('pointer-released',b);
    if(shift)ui.window.dispatchEvent({type:'key-released',text:ui.shift});
    await wait(10);
    c.actual=[ui.anchor,ui.caret].sort((a,b)=>a-b);
    for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:'z'});
    c.text=ui.value;
    if(JSON.stringify(c.directions)!==JSON.stringify(c.nativeDirections)||JSON.stringify(c.during)!==JSON.stringify(c.live)||String(c.range)!==String(c.actual)||c.result!==c.text)fail.push(c);
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 fs.writeFileSync(path.join(dir,words?'words.json':process.argv.includes('--paced')?'paced.json':'result.json'),JSON.stringify(cases,null,2));
 console.log(cases.length,wordDrag?'word drags':twice?'double clicks':shift?'Shift-click cases':'drag and click cases',fail.length,'differences',fail.slice(0,2));
 assert.equal(cases.length,wordDrag?96:twice?48:120);assert.equal(fail.length,0);
}
run().catch(e=>{console.error(e);process.exitCode=1});
