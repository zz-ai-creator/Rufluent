const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core'),compile=require('../tools/provider.cjs');
const exec=require('node:child_process').execFileSync;
const align=process.argv[2]||'left';
assert.ok(['left','center','right'].includes(align));
const fluentAlign={left:'start',center:'center',right:'end'}[align];
const punct=process.argv.includes('--punct');
const latin=process.argv.includes('--latin'),edges=process.argv.includes('--edges'),pad=punct||edges||latin?28:0;
const dir=path.resolve(__dirname,'../.local/text-flow'+(punct?'-punct':latin?'-latin':edges?'-edges':'')+(align==='left'?'':'-'+align));
fs.mkdirSync(dir,{recursive:true});
const cases=[];
for(const lang of ['zh-CN','ja-JP','ko-KR','en-US'])
 for(const text of punct?['東京、京都。','設計（東京）','北京，上海。','東京「京都」 UI']:latin?['Workspace','International team','Design-system UI','  Save   project  ']:edges?['Design-system 设计','  Studio   東京  ','Workspace 设计','File-name  東京 42']:['Design 设计 2026','東京 Tokyo 42','Studio 東京 Design lead','Design 设计团队 2026'])
 for(const width of punct||edges||latin?[54,68,80,96,110,130]:[54,68,80,96,110,150])cases.push({lang,text,width});
const xy=i=>[i%6*166,Math.floor(i/6)*104];
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,Body1} from '@fluentui/react-components';
 createRoot(document.getElementById('root')).render(<FluentProvider theme={webLightTheme}>
  {${JSON.stringify(cases)}.map(({lang,text,width},i)=><Body1 key={i} lang={lang} data-case={i}
   align="${fluentAlign}" style={{position:"absolute",left:i%6*166+${pad},top:Math.floor(i/6)*104,width}}>{text}</Body1>)}
 </FluentProvider>);
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function run(){
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:996,height:1664}});
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  await p.locator('[data-case]').last().waitFor();
  const heights=await p.locator('[data-case]').evaluateAll(nodes=>nodes.map(n=>n.getBoundingClientRect().height));
  assert.equal(heights.length,cases.length);
  cases.forEach((c,i)=>c.height=heights[i]);
  if(punct){
   const session=await p.context().newCDPSession(p);
   await session.send('DOM.enable');await session.send('CSS.enable');
   const {root}=await session.send('DOM.getDocument');
   const {nodeIds}=await session.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'[data-case]'});
   const chars=await p.locator('[data-case]').evaluateAll(nodes=>nodes.map(n=>{
    const r=document.createRange(),rect=n.getBoundingClientRect();
    return Array.from(n.textContent,(ch,i)=>{
     r.setStart(n.firstChild,i);r.setEnd(n.firstChild,i+1);
     const b=r.getBoundingClientRect();
     return [ch,b.x-rect.x,b.y-rect.y,b.width];
    });
   }));
   for(const [i,nodeId] of nodeIds.entries()){
    const {fonts}=await session.send('CSS.getPlatformFontsForNode',{nodeId});
    Object.assign(cases[i],{chars:chars[i],fonts:fonts.map(f=>[f.familyName,f.glyphCount])});
   }
  }
  await p.screenshot({path:path.join(dir,'chrome.png')});
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'cases.json'),JSON.stringify(cases));
 // Draw a marker just outside the text column at the computed bottom edge.
 const src=compile(`
 import { RBody1 } from "../../base/typography.slint";
 export component Demo inherits Window {
   width:996px; height:1664px; background:#fff;
   ${cases.map(({lang,text,width},i)=>{
    const [x,y]=xy(i);
    return `line${i} := RBody1 { x:${x+pad}px; y:${y}px; width:${width}px; height:self.preferred-height;
     ${align==='left'?'':'align: '+fluentAlign+';'} lang:"${lang}"; text:"${text}"; }
     Rectangle { x:${x+162}px; y:${y}px + line${i}.height; width:1px; height:1px; background:#000; }`;
   }).join('\n')}
 }`);
 fs.writeFileSync(path.join(dir,'demo.slint'),src);
 exec(process.env.SLINT_VIEWER||path.resolve(dir,'../bin/slint-viewer.exe'),
  ['--edition','1.19','--style','fluent','--backend','winit-skia-software','--screenshot','native.png','demo.slint'],
  {cwd:dir,env:{...process.env,SLINT_SCALE_FACTOR:'1'}});
 const compare=name=>exec('python',[path.resolve(__dirname,'text-flow.py'),name],{cwd:dir,stdio:'inherit'});
 compare('native');
 process.env.SLINT_BACKEND='winit-skia-software';
 process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),layout=require('../tools/text-layout.cjs')(slint);
 const inputs=cases.map(({text,width,lang})=>({...layout(text,{width,lang}),column:width,lang}));
 const dynamic=`
 import { RBody1 } from "../../base/typography.slint";
 export struct Entry {
  text:string, column:float, lang:string,
  runs:[{kind:int,value:string}], flow:[{kind:int,value:string}],
  boxes:[{left:length,top:length,extent:length}]
 }
 export component Dynamic inherits Window {
   width:996px; height:1664px; background:#fff;
   in property <[Entry]> entries;
   for entry[i] in root.entries: Rectangle {
    x:mod(i,6)*166px; y:floor(i/6)*104px; width:166px; height:104px;
    line := RBody1 {
      x:${pad}px; y:0px; width:entry.column*1px; height:self.preferred-height;
      ${align==='left'?'':'align: '+fluentAlign+';'} lang:entry.lang;
      text:entry.text; font-runs:entry.runs; font-flow:entry.flow; flow-boxes:entry.boxes;
    }
    Rectangle { x:162px; y:line.height; width:1px; height:1px; background:#000; }
   }
 }`;
 fs.writeFileSync(path.join(dir,'dynamic.slint'),dynamic);
 fs.writeFileSync(path.join(dir,'data.json'),JSON.stringify({entries:inputs}));
 exec(process.env.SLINT_VIEWER||path.resolve(dir,'../bin/slint-viewer.exe'),
  ['--edition','1.19','--style','fluent','--backend','winit-skia-software','--load-data','data.json','--screenshot','dynamic.png','dynamic.slint'],{cwd:dir});
 compare('dynamic');
}
run().catch(e=>{console.error(e);process.exitCode=1});
