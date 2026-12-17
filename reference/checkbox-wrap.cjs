const isSwitch=process.argv.includes('--switch'),kind=isSwitch?'switch':'checkbox',cols=isSwitch?6:4,stride=160;
const {chromium}=require('playwright-core'),path=require('path'),fs=require('fs');
const labels={'en-US':'Enable live preview for selected objects','zh-CN':'为当前选中的所有对象启用实时预览功能','ja-JP':'選択したすべての項目のプレビューを有効にする','ko-KR':'선택한 모든 항목의 실시간 미리 보기 사용'};
const cell=isSwitch?256:224;
const dir=path.resolve(__dirname,'../.local/'+kind+'-wrap');
fs.mkdirSync(dir,{recursive:true});
const code=require('esbuild').buildSync({stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {flushSync} from 'react-dom';
 import {${isSwitch?"Switch":"Checkbox"} as Control,FluentProvider} from '@fluentui/react-components';
 import {themes} from './gallery-themes.js';
 const root=createRoot(document.querySelector('#root'));
 window.show=(rtl,lang,label,scheme)=>flushSync(()=>root.render(<FluentProvider lang={lang} key={lang+rtl+scheme} dir={rtl?'rtl':'ltr'} theme={themes[scheme]} style={{height:${3*stride}}}>
 {Array.from({length:${cols*3}},(_,i)=><Control key={i} required label={label}
  size={i%2?'${isSwitch?'small':'large'}':'medium'} labelPosition={i%${cols}>=4?'above':i%${cols}>=2?'before':'after'}
  style={{position:'absolute',left:8+i%${cols}*${cell},top:8+Math.floor(i/${cols})*${stride},width:[${isSwitch?"156,178":"132,164"},206][Math.floor(i/${cols})]}}/>)}
 </FluentProvider>));`},bundle:true,write:false,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:cell*cols,height:3*stride}});
  await p.setContent('<body style="margin:0"><div id="root"></div>');
  await p.addScriptTag({content:code});
  const traces=[];
  const cdp=await p.context().newCDPSession(p);
  await cdp.send('DOM.enable');
  await cdp.send('CSS.enable');
  for(let scheme=0;scheme<9;scheme++)for(const [lang,label] of Object.entries(labels))for(const rtl of [false,true]){
   const prefix=lang+'-'+rtl+'-'+scheme;
   await p.mouse.move(1,1);
   await p.evaluate(args=>show(...args),[rtl,lang,label,scheme]);
   await p.evaluate(()=>document.fonts.ready);
   const {root}=await cdp.send('DOM.getDocument');
   const {nodeId}=await cdp.send('DOM.querySelector',{nodeId:root.nodeId,selector:'label'});
   const {fonts}=await cdp.send('CSS.getPlatformFontsForNode',{nodeId});
   if(!rtl&&(!scheme||scheme===7))console.log(scheme,lang,fonts.map(f=>[f.familyName,f.glyphCount]));
   const rows=await p.locator(isSwitch?'.fui-Switch':'.fui-Checkbox').evaluateAll(nodes=>nodes.map(n=>
    [n,n.querySelector('input'),n.querySelector('label'),n.querySelector('.fui-Label__required')].map(el=>{
      const {x,y,width,height}=el.getBoundingClientRect();
      return [x,y,width,height];
    })));
   fs.writeFileSync(path.join(dir,prefix+'.json'),JSON.stringify(rows));
   await p.screenshot({path:path.join(dir,prefix+'.png')});
   const steps=[];
   for(const [i,[root,input,label,mark]] of rows.entries()){
    for(const [x,y] of [[mark[0]+mark[2]/2,mark[1]+mark[3]/2],[input[0]+8,input[1]+input[3]-4],
      [label[0]+15,label[1]+15],[root[0]+root[2]+4,root[1]+10]]){
      await p.mouse.click(x,y);
      const all=await p.locator('input').evaluateAll(items=>items.map(el=>el.checked));
      steps.push({i,x,y,checked:all[i],all});
    }
   }
   traces.push({scheme,rtl,lang,label,fonts,steps});
  }
  fs.writeFileSync(path.join(dir,'actions.json'),JSON.stringify(traces));
 }finally{await browser.close()}
})();
