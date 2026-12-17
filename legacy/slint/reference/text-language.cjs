const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const cases=['zh-CN','ja-JP','ko-KR','en-US'].flatMap(lang=>
 ['Fluent UI 2','0123456789','Save (Ctrl+S)','A_B / 12.5%','V9: "Text"','C:\\Files','...','中文','日本語','한국어','Design 设计 2026','東京 Tokyo 42'].map(text=>({lang,text})));
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,Body1} from '@fluentui/react-components';
 createRoot(document.getElementById('root')).render(<FluentProvider theme={webLightTheme}>
  {${JSON.stringify(cases)}.map(({lang,text},i)=><Body1 key={i} lang={lang} data-case={i} style={{display:'block',width:'max-content'}}>{text}</Body1>)}
 </FluentProvider>);
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function run(){
 const dir=path.resolve(__dirname,'../.local/text-language');
 fs.mkdirSync(dir,{recursive:true});
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:320,height:1000}});
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  await p.locator('[data-case]').last().waitFor();
  const widths=await p.locator('[data-case]').evaluateAll(nodes=>nodes.map(n=>n.getBoundingClientRect().width));
  await p.screenshot({path:path.join(dir,'chrome.png')});
  const session=await p.context().newCDPSession(p);
  await session.send('DOM.enable');await session.send('CSS.enable');
  const {root}=await session.send('DOM.getDocument');
  const {nodeIds}=await session.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'[data-case]'});
  assert.equal(nodeIds.length,cases.length);
  for(const [i,nodeId] of nodeIds.entries()){
   const {fonts}=await session.send('CSS.getPlatformFontsForNode',{nodeId});
   Object.assign(cases[i],{width:widths[i],fonts:fonts.map(f=>f.familyName)});
  }
 }finally{await browser.close()}
 process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui'),compile=require('../tools/provider.cjs');
 const {Probe}=slint.loadSource(compile(`
 import { RPersona } from "../base/persona.slint";
 import { RBody1 } from "../base/typography.slint";
 import { RFluentProvider } from "../base/provider.slint";
 export component Probe inherits Window {
    in property <string> locale;
    in property <string> sample;
    in property <[{kind:int,value:string}]> parts;
    RFluentProvider { lang:root.locale; label := RBody1 { font-runs:root.parts; text:root.sample; }
        person := RPersona { name:root.sample; secondary-text:"2026"; }
        custom := RBody1 { text:root.sample; font-family:"Verdana"; } }
    out property <string> personal: person.font-family;
    out property <string> explicit: custom.font-family;
    out property <string> face: label.font-family;
    out property <float> advance: label.preferred-width/1px;
 }`),path.join(__dirname,'text-language.slint'),{style:'fluent',quiet:true});
 const ui=new Probe();
 for(const row of cases){
  ui.locale=row.lang;ui.sample=row.text;ui.parts=new slint.ArrayModel(compile.fontRuns(row.text));
  // Slint instantiates dynamic layout repeaters on the first layout pass.
  if(ui.parts.rowCount()){ui.show();ui.hide()}
  assert.equal(ui.explicit,"Verdana");
  Object.assign(row,{personal:ui.personal,face:ui.face,advance:ui.advance,error:Math.abs(ui.advance-row.width)});
 }
 fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(cases,null,2));
 const ascii=cases.filter(c=>/^[ -~]+$/.test(c.text));
 assert.equal(ascii.length,28);
 const bad=ascii.filter(c=>c.fonts.length!==1||c.fonts[0]!==c.face||c.personal!==c.face||c.error>=1);
 console.log('ASCII',ascii.length,'failed',bad.length,bad.slice(0,1));
 console.log('Mixed',cases.filter(c=>c.fonts.length>1).map(c=>[c.lang,c.text,c.error]));
 const single=cases.filter(c=>c.fonts.length===1);
 assert.equal(single.length,40);
 assert.ok(single.every(c=>c.error<1));
 assert.equal(bad.length,0);
 const mixed=cases.filter(c=>c.fonts.length>1);
 assert.equal(mixed.length,8);
 assert.ok(mixed.every(c=>c.error<1));
 const source=compile(`
 import { RBody1 } from "../../base/typography.slint";
 export component Runs inherits Window {
    width: 240px; height: 160px; background: #ffffff;
    ${mixed.map((row,i)=>'RBody1 { x:0px; y:'+i*20+'px; height:20px; width:240px; lang:"'+row.lang+'"; text:'+JSON.stringify(row.text)+'; }').join('\n')}
 }`);
 assert.equal(source.match(/font-runs:/g)?.length,8);
 fs.writeFileSync(path.join(dir,'runs.slint'),source);
 const exec=require('node:child_process').execFileSync;
 exec(process.env.SLINT_VIEWER||path.resolve(dir,'../bin/slint-viewer.exe'),
    ['--edition','1.19','--style','fluent','--backend','winit-skia-software','--screenshot','native.png','runs.slint'],{cwd:dir});
 exec('python',[path.resolve(__dirname,'text-language.py')],{cwd:dir,stdio:'inherit'});
 if(process.argv.includes('--pixels')){
  const scores=JSON.parse(fs.readFileSync(path.join(dir,'scores.json'),'utf8'));
  assert.equal(scores.length,mixed.length);
  assert.ok(scores.every(score=>score<10),'Mixed text RGB mismatch');
 }
}
run().catch(e=>{console.error(e);process.exitCode=1});
