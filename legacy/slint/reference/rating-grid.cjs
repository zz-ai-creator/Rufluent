const {chromium}=require('playwright-core');
const path=require('node:path'),assert=require('node:assert/strict');
const code=require('esbuild').buildSync({absWorkingDir:__dirname,stdin:{resolveDir:__dirname,loader:'jsx',contents:`
 import React from 'react';
 import {createRoot} from 'react-dom/client';
 import {FluentProvider,webLightTheme,Rating} from '@fluentui/react-components';
 const root=createRoot(document.getElementById('root'));
 window.show=props=>root.render(<FluentProvider dir={props.dir} theme={webLightTheme}>
  <Rating key={props.id} data-case={props.id} size={props.size} step={props.step} style={{position:'absolute',left:8,top:8,width:props.width}}/>
 </FluentProvider>);`},write:false,bundle:true,minify:true,define:{'process.env.NODE_ENV':'"production"'}}).outputFiles[0].text;
async function test(){
 const browser=await chromium.launch({channel:'chrome'});
 try {
  const p=await browser.newPage();
  await p.setContent('<div id="root"></div>');
  await p.addScriptTag({content:code});
  const slint=require('slint-ui');
  const Probe=slint.loadSource(`
    import { RRating } from "rating.slint";
    export component Probe inherits Window {
        width:256px; height:256px;
        in property <length> extent;
        in property <int> variant;
        in property <bool> rtl;
        in property <bool> half;
        in-out property <float> current;
        out property <float> preview:r.preview;
        out property <length> measured:r.height;
        in property <int> item;
        out property <length> left:r.item-x(item);
        out property <length> top:r.item-y(item);
        out property <string> next:Key.RightArrow;
        r := RRating {
            x:8px; y:8px; width:root.extent; height:self.preferred-height;
            rtl:root.rtl; half:root.half; value <=> root.current;
            size:root.variant == 0 ? small : root.variant == 1 ? medium : root.variant == 2 ? large : extra-large;
        }
    }`,path.resolve(__dirname,'../base/probe.slint'),{style:'fluent'}).Probe;
  const ui=new Probe();
  slint.runEventLoop({quitOnLastWindowClosed:false});
  const send=e=>ui.window.dispatchEvent(e),wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  await wait(250);
  send({type:'window-active-changed',active:true});
  let id=0,clicks=0;
  for(const [variant,size] of ['small','medium','large','extra-large'].entries()){
   const unit=[12,16,20,28][variant];
   for(const width of [unit*2+5,unit*3,unit*6])for(const rtl of [false,true])for(const step of [1,.5]){
    await p.evaluate(props=>show(props),{size,width,step,dir:rtl?'rtl':'ltr',id:++id});
    const radios=p.locator('input[type=radio]');
    await p.locator('[data-case="'+id+'"]').waitFor();
    assert.equal(await radios.count(),5/step);
    const boxes=await radios.evaluateAll(nodes=>nodes.map(el=>{
        const b=el.getBoundingClientRect();
        return {x:b.left+b.width/2,y:b.top+b.height/2,value:Number(el.value)};
    }));
    ui.current=0;ui.extent=width;ui.variant=variant;ui.rtl=rtl;ui.half=step===.5;
    const root=await p.locator('.fui-Rating').boundingBox();
    assert.equal(ui.measured,root.height);
    const stars=await p.locator('.fui-RatingItem').evaluateAll(nodes=>nodes.map(el=>{
        const rect=el.getBoundingClientRect();
        return [rect.left-8,rect.top-8,rect.width,rect.height];
    }));
    assert.equal(stars.length,5);
    stars.forEach((box,i)=>{
        ui.item=i;
        assert.deepEqual([ui.left,ui.top,unit,unit],box);
    });
    const selected=()=>p.evaluate(()=>Number(document.querySelector('input:checked')?.value??0));
    async function click(position){
        await p.mouse.click(position.x,position.y);
        for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
            send({type,position,button:'left'});await wait(12);
        }
        assert.equal(ui.current,await selected(),JSON.stringify({size,width,rtl,step,position,actual:ui.current}));
    }
    for(const {x,y,value} of boxes){
        await click({x,y});
        assert.equal(ui.preview,value);
        clicks++;
    }
    await p.keyboard.press('ArrowRight');
    for(const type of ['key-pressed','key-released']){send({type,text:ui.next});await wait(24)}
    assert.equal(ui.current,await selected(),JSON.stringify({size,width,rtl,step,actual:ui.current,expected:await selected()}));
    const painted=()=>p.locator('.fui-RatingItem').evaluateAll(stars=>stars.reduce((sum,star)=>
        sum+(star.querySelector('.fui-RatingItem__selectedIcon')?
          star.querySelector('.fui-RatingItem__unselectedIcon') ? 0.5 : 1 : 0),0));
    const move=async ({x,y})=>{
        await p.mouse.move(x,y);
        send({type:'pointer-moved',position:{x,y}});
        await wait(40);
        const expected=await painted();
        assert.equal(ui.preview,expected,JSON.stringify({size,width,rtl,step,x,y,expected,actual:ui.preview}));
    };
    await move(boxes[2]);
    const gap={x:rtl?10:width+6,y:root.height+4};
    await move(gap);
    await click(gap);
    assert.equal(ui.preview,await painted());
    await move({x:236,y:236});
   }
  }
  console.log(id,'Rating layouts and arrow selections,',clicks,'radio clicks and previews matched');
 } finally {await browser.close()}
}
process.env.SLINT_BACKEND='winit-skia-software';
test().then(()=>process.exit(0),e=>{console.error(e);process.exit(1)});
