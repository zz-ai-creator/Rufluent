const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const grayscale=process.argv.includes('--grayscale');
const dir=path.resolve(__dirname,'../.local/rating-display',grayscale?'grayscale':'.');
fs.mkdirSync(dir,{recursive:true});
const fixtures=[{}, {value:0},{count:0},{value:3.7,count:1128},{value:4.25,count:1000001},
 {value:0.25,count:999},{value:4.95,count:1000,compact:true},
 {value:3.5,count:12345678},{value:4,count:555,valueText:null},{value:2,count:888,countText:null},
 {value:3.5,count:45,valueText:'Good',countText:'45 reviews'},
 {value:5,count:2,'aria-label':'Excellent'},{value:4.5,count:120,'aria-label':'非常满意'},
 {value:1.2,count:1000000000},{value:3.8,count:2147483647}];
const code=require('esbuild').buildSync({absWorkingDir:__dirname,stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,RatingDisplay} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=(items,rtl)=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
  {items.map((props,i)=><RatingDisplay key={i} {...props} style={{position:'absolute',top:12+32*i,left:8,width:320}}/>)}
 </FluentProvider>);`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:grayscale?['--disable-lcd-text']:[]});
 const cases=[];
 try{
  for(const locale of ['en-US','zh-CN','ja-JP','ko-KR','fr-FR','de-DE','hi-IN']){
   const p=await browser.newPage({locale,viewport:{width:336,height:496}});
   const cdp=await p.context().newCDPSession(p);
   await p.setContent('<body style="margin:0"><div id="root"></div>');
   await p.addScriptTag({content:code});
   for(const rtl of [false,true]){
    await p.evaluate(args=>show(...args),[fixtures,rtl]);
    await p.waitForTimeout(100);
    const texts=await p.locator('.fui-RatingDisplay').evaluateAll(nodes=>nodes.map(el=>[
     el.querySelector('.fui-RatingDisplay__valueText')?.textContent||'',
     el.querySelector('.fui-RatingDisplay__countText')?.textContent||'']));
    const tree=await cdp.send('Accessibility.getFullAXTree');
    const names=tree.nodes.filter(n=>n.role.value==='image').map(n=>n.name.value);
    assert.equal(names.length,fixtures.length);
    const id=cases.length;
    await p.screenshot({path:path.join(dir,id+'.png')});
    cases.push({locale,rtl,id,names,texts});
   }
   await p.close();
  }
 }finally{await browser.close()}
 fs.writeFileSync(path.join(dir,'tests.json'),JSON.stringify({fixtures,cases}));
 console.log(cases[0].names,cases.map(c=>c.texts[7][1]));
})().catch(e=>{console.error(e);process.exitCode=1});
