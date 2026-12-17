const {chromium}=require('playwright-core');
const path=require('node:path'),assert=require('node:assert/strict');
const code=require('esbuild').buildSync({absWorkingDir:__dirname,stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,RatingDisplay} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=(items,rtl)=>root.render(<FluentProvider dir={rtl?'rtl':'ltr'} theme={webLightTheme}>
  {items.map((props,i)=><RatingDisplay key={i} {...props} style={{position:'absolute',top:8+256*Math.floor(i/5),left:8+256*(i%5),width:props.style.width}}/>)}
 </FluentProvider>);`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:[]});
 try{
  const p=await browser.newPage({locale:'en-US'});
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  process.env.SLINT_BACKEND='winit-skia-software';
  const slint=require('slint-ui');
  // Observe private text rectangles without adding test properties to the library.
  const source=require('../tools/utf8.cjs').read(path.resolve(__dirname,'../base/rating.slint'))
    .replace('score := Text {',`
      out property <length> sx:score.x;
      out property <length> sy:score.y + score.height/2;
      out property <length> tx:total.x;
      out property <length> ty:total.y + total.height/2;
      score := Text {`);
  const Probe=slint.loadSource(source+`
    export component Probe inherits Window {
      in property <length> extent;
      in property <int> variant;
      in property <bool> reverse;
      in property <bool> single;
      in property <string> lang;
      in property <string> rating;
      in property <string> reviews;
      in property <bool> hide-score;
      in property <bool> hide-count;
      d := RRatingDisplay {
        height:self.preferred-height; lang:root.lang; width:root.extent; rtl:root.reverse; compact:root.single;
        size:root.variant == 0 ? small : root.variant == 1 ? medium : root.variant == 2 ? large : extra-large;
        value:3.5; count:123;
        value-text:root.hide-score ? "" : root.rating;
        count-text:root.hide-count ? "" : root.reviews;
      }
      out property <length> sx:d.sx;
      out property <length> sy:d.sy;
      out property <length> tx:d.tx;
      out property <length> ty:d.ty;
      out property <length> measured:d.preferred-height;
    }`,path.resolve(__dirname,'../base/probe.slint'),{style:'fluent'}).Probe;
  const ui=new Probe(),sizes=['small','medium','large','extra-large'];
  const items=sizes.flatMap(size=>[48,64,80,100,120,160,240].flatMap(width=>
    [{},{compact:true},{valueText:null},{countText:null},{valueText:null,countText:null}]
      .map(props=>({value:3.5,count:123,size,style:{width},...props}))));
  for(const size of sizes)for(const width of [80,100,120,160,240]){
    items.push({size,style:{width},value:3.5,count:123,lang:'zh-CN',valueText:'用户总体评价非常满意',countText:'来自已验证用户的评价'});
    items.push({size,style:{width},value:3.5,count:123,valueText:'Very good overall rating',countText:'123 verified reviews'});
  }
  const fs=require('node:fs'),dir=path.resolve(__dirname,'../.local/rating-display');
  fs.mkdirSync(dir,{recursive:true});
  const samples=[];
  await p.setViewportSize({width:1280,height:2048});
  for(const rtl of [false,true]){
    const rows=items.filter(item=>item.valueText);
    await p.evaluate(args=>show(...args),[rows,rtl]);
    await p.waitForFunction(n=>document.querySelectorAll('.fui-RatingDisplay').length===n,rows.length);
    const boxes=await p.locator('.fui-RatingDisplay').evaluateAll(ns=>ns.map(n=>{
      const base=n.getBoundingClientRect();
      return ['valueText','countText'].map(slot=>{
        const el=n.querySelector('.fui-RatingDisplay__'+slot);
        const r=el.getBoundingClientRect();
        return [r.left-base.left,r.top-base.top,r.width,r.height,parseFloat(getComputedStyle(el).lineHeight)];
      });
    }));
    rows.forEach((item,i)=>samples.push({...item,i,rtl,boxes:boxes[i]}));
    await p.screenshot({path:path.join(dir,'wrap-'+rtl+'.png')});
    await p.evaluate(args=>show(...args),[items,rtl]);
    await p.waitForFunction(([n,dir])=>document.querySelectorAll('.fui-RatingDisplay').length===n &&
      document.querySelector('.fui-FluentProvider').dir===dir,[items.length,rtl?'rtl':'ltr']);
    const heights=await p.locator('.fui-RatingDisplay').evaluateAll(ns=>ns.map(n=>{
      const box=slot=>{
        const el=n.querySelector('.fui-RatingDisplay__'+slot);
        if(!el)return null;
        const rect=el.getBoundingClientRect(),parent=n.getBoundingClientRect();
        return [rect.left-parent.left,rect.top-parent.top+rect.height/2];
      };
      return {height:n.offsetHeight,s:box('valueText'),t:box('countText')};
    }));
    items.forEach((item,i)=>{
      ui.extent=item.style.width;
      ui.variant=sizes.indexOf(item.size);
      ui.reverse=rtl;
      ui.single=!!item.compact;
      ui.lang=item.lang??'en-US';
      ui.rating=item.valueText??'3.5';
      ui.reviews=item.countText??'123';
      ui.hide_score=item.valueText===null;
      ui.hide_count=item.countText===null;
      assert.equal(ui.measured,heights[i].height,JSON.stringify({item,rtl,actual:ui.measured,expected:heights[i]}));
      for(const slot of ['s','t']){
        const pos=heights[i][slot];
        assert.equal(!!pos,slot==='s'?!ui.hide_score:!ui.hide_count);
        if(!pos)continue;
        const x=ui[slot+'x'],y=ui[slot+'y'];
        assert.ok(Math.abs(x-pos[0])<=1 && Math.abs(y-pos[1])<=1,
          JSON.stringify({item,rtl,slot,x,y,pos}));
      }
    });
  }
  fs.writeFileSync(path.join(dir,"wrap.json"),JSON.stringify(samples));
  console.log(items.length*2,'RatingDisplay heights and text positions match React');
 }finally{await browser.close()}
})();
