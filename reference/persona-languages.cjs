const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const dir=path.resolve(__dirname,'../.local/persona-languages');
fs.mkdirSync(dir,{recursive:true});
const strings=[
 ['Ada Augusta Lovelace','Lead designer for the team','Digital design and research','London United Kingdom'],
 ['王小明','产品设计与用户体验研究','数字媒体与交互设计工作室','中国上海市浦东新区'],
 ['佐藤ゆかり','プロダクトデザインリーダー','デジタルデザイン研究チーム','日本東京都千代田区'],
 ['김민준','제품 디자인 팀 리더','디지털 디자인 연구팀','대한민국 서울특별시']
];
const cases=[];
for(const [lang,text] of strings.entries())for(const compact of [false,true])
 for(const size of ['extra-small','medium','huge'])for(const pos of ['after','before','below'])
 for(const width of [120,148,172,196,220])cases.push({lang,text,compact,size,pos,width});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {Persona,FluentProvider,webLightTheme} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=cases=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>
  {cases.map(({lang,text,compact,size,pos,width},i)=><Persona lang={['en','zh-CN','ja','ko'][lang]} key={i} size={size} textPosition={pos}
   style={{width}} presenceOnly={compact} presence={{status:'available'}}
   name={text[0]} secondaryText={text[1]} tertiaryText={text[2]} quaternaryText={text[3]}/>)}
 </FluentProvider>));
`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function capture(){
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');await p.addScriptTag({content:code});
  const boxes=await p.evaluate(async cases=>{
   show(cases);await document.fonts.ready;
   return [...document.querySelectorAll('.fui-Persona')].map(el=>{
    const b=el.getBoundingClientRect();
    return [b.height,...[...el.children].sort((a,b)=>Number(!!b.matches(".fui-Persona__avatar,.fui-Persona__presence"))-Number(!!a.matches(".fui-Persona__avatar,.fui-Persona__presence"))).flatMap(slot=>{const r=slot.getBoundingClientRect();return [r.y-b.y,r.height]})];
   });
  },cases);
  const session=await p.context().newCDPSession(p);
  await session.send('DOM.enable');await session.send('CSS.enable');
  const {root}=await session.send('DOM.getDocument');
  const {nodeIds}=await session.send('DOM.querySelectorAll',{nodeId:root.nodeId,selector:'.fui-Persona__secondaryText'});
  for(let lang=0;lang<4;lang++){
   const {fonts}=await session.send('CSS.getPlatformFontsForNode',{nodeId:nodeIds[cases.findIndex(c=>c.lang===lang)]});
   console.log(lang,fonts.map(f=>[f.familyName,f.glyphCount]));
  }
  assert.equal(boxes.length,cases.length);
  cases.forEach((c,i)=>c.expected=boxes[i]);
 }finally{await browser.close()}
}
async function run(){
 await capture();
 process.env.SLINT_BACKEND='winit-skia-software';process.env.SLINT_SCALE_FACTOR='1';
 const slint=require('slint-ui');
 const compile=require('../tools/provider.cjs');
 const file=path.resolve(__dirname,'../gallery/only-persona-languages.slint');
 compile.build(file+'.in',{check:true});
 const source=fs.readFileSync(file,'utf8').replace('inherits Window {',`inherits Window {
    out property <string> report: first.locale + "|" + first.face + "|" + (first.words ? "yes" : "no")
       + "|" + nested.locale + "|" + nested.face + "|" + fixed.locale + "|" + sibling.locale;
 `);
 const {LanguageGallery}=slint.loadSource(source,file,{style:'fluent',quiet:true});
 const gallery=new LanguageGallery();
 for(const [locale,font,words] of [
    ['zh-CN','Microsoft YaHei','no'],['ZH_hans_CN','Microsoft YaHei','no'],['zh-SG','Microsoft YaHei','no'],
    ['ja-JP','Yu Gothic','no'],['ko-KR','Segoe UI','no'],['en-US','Segoe UI','yes'],
    ['zh-TW','Segoe UI','no'],['jaX','Segoe UI','yes'],['','Segoe UI','yes']
 ]){
    gallery.locale=locale;
    assert.equal(gallery.report,[locale,font,words,'ja-JP','Yu Gothic','ko-KR','en-US'].join('|'));
 }
 const {Probe}=slint.loadSource(compile(`
 import { RFluentProvider } from "../base/provider.slint";
 import { RPersona, PersonaSize, PersonaPosition } from "../base/persona.slint";
 export component Probe inherits Window {
  in property<[string]> labels;
  in property<string> locale;
  in property<int> w;
  in property<bool> compact;
  in property<PersonaSize> size;
  in property<PersonaPosition> pos;
  RFluentProvider { lang:root.locale;
  item := RPersona {
   width:root.w*1px; height:self.preferred-height; size:root.size; text-position:root.pos;
   presence-only:root.compact; presence:true;
   name:root.labels[0];secondary-text:root.labels[1];tertiary-text:root.labels[2];quaternary-text:root.labels[3];
  }
  }
  out property<float> h:item.height/1px;
  ${['media','primary','secondary','tertiary','quaternary'].map((k,i)=>'out property<float> y'+i+':item.'+k+'-box.top/1px;out property<float> h'+i+':item.'+k+'-box.block-size/1px;').join(' ')}
 }`),path.resolve(__dirname,'persona-languages.slint'),{style:'fluent',quiet:true});
 const ui=new Probe();
 for(const c of cases){
  Object.assign(ui,{labels:c.text,locale:['en-US','zh-CN','ja-JP','ko-KR'][c.lang],w:c.width,compact:c.compact,size:c.size,pos:c.pos});
  c.actual=[ui.h,...Array.from({length:5},(_,i)=>[ui['y'+i],ui['h'+i]]).flat()];
 }
 fs.writeFileSync(path.join(dir,'result.json'),JSON.stringify(cases,null,2));
 const bad=cases.filter(c=>JSON.stringify(c.expected)!==JSON.stringify(c.actual));
 console.log(cases.length,strings.map((_,i)=>bad.filter(c=>c.lang===i).length),bad.slice(0,1));
 assert.equal(cases.length,360);assert.ok(cases.every(c=>c.expected.length===11));assert.equal(bad.length,0);
}
run().catch(e=>{console.error(e);process.exitCode=1});
