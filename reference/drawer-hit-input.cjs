const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-drawer-nested.slint');
const keys={Enter:'Return',Escape:'Escape',Shift:'Shift',Tab:'Tab'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file)
 .replace('inherits Window {','inherits Window {'+fields+`
    in property <int> enter-ms: 250;
    in property <int> exit-ms: 250;
    out property <float> px: inner.panel-x / 1px;
    out property <float> progress: inner.panel-progress;
 `)
 .replace('inner := ROverlayDrawer {','inner := ROverlayDrawer { sample-time: (self.open ? root.enter-ms : root.exit-ms) * 1ms;')
 .replace('at-end: true; rtl: root.rtl; reduced-motion: root.reduced-motion;', 'at-end: true; rtl: root.rtl; reduced-motion: false;');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).NestedDrawers;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const tests=vmUtf8.json(path.resolve(__dirname,'../.local/drawer-nested/hits.json'));
 assert.equal(tests.length,32);
 assert.equal(new Set(tests.map(c=>[c.rtl,c.alert,c.exit,c.target,c.ms].join('/'))).size,32);
 const errors=[];
 for(const c of tests){
   const ui=new Probe({rtl:c.rtl,alert:c.alert,footer:true,reduced_motion:true});
   const send=e=>ui.window.dispatchEvent(e);
   const press=async key=>{
     for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+key]});
     await wait(40);
   };
   const click=async ([x,y])=>{
     for(const type of ['pointer-moved','pointer-pressed','pointer-released'])send({type,position:{x,y},button:'left'});
     await wait(40);
   };
   await wait(65);send({type:'window-active-changed',active:true});
   for(const key of ['Tab','Enter','Tab'])await press(key);
   if(!c.exit)ui.enter_ms=5;
   await press('Enter');
   if(!c.exit){
     ui.enter_ms=c.ms;
     await wait(40);
   }
   if(c.exit){
     // Key-up belongs to the start of the exit, before seeking the animation.
     ui.exit_ms=0;
     await press('Escape');
     ui.exit_ms=c.ms;
     await wait(40);
   }
   assert(ui.progress>0&&ui.progress<1);
   const px=ui.px;
   assert.equal(ui.active,c.focus,"focus at "+c.id);
   assert.equal(ui.depth,c.exit?1:2);
   assert(Math.abs(px-c.panelX)<1,JSON.stringify({id:c.id,px,expected:c.panelX}));
   await click(c.pos);
   if(ui.events!==c.events)errors.push([c.id,c.target,c.exit,px,ui.events,c.events]);
   if(c.exit){
     ui.exit_ms=250;
     await wait(40);
     assert.equal(ui.progress,0);
     await click(c.after.point);
     assert.equal(ui.depth,2);
     assert.equal(ui.events,c.after.events);
   }
 }
 // Exercise the actual completion timer without seeking or injecting a pointer.
 for(const rtl of [false,true])for(const alert of [false,true]){
   const ui=new Probe({rtl,alert,footer:true,reduced_motion:true,enter_ms:-1,exit_ms:-1});
   const send=e=>ui.window.dispatchEvent(e);
   const key=k=>{
     for(const type of ['key-pressed','key-released'])send({type,text:ui['k'+k]});
   };
   await wait(75);
   send({type:'window-active-changed',active:true});
   for(const k of ['Tab','Enter','Tab']){key(k);await wait(50)}
   key('Enter');await wait(350);
   assert.equal(ui.active,'Close Inner');
   key('Escape');await wait(85);
   assert.equal(ui.active,'Close Inner');
   assert(ui.progress>0&&ui.progress<1);
   await wait(245);
   assert.equal(ui.progress,0);
   assert.equal(ui.active,'Details');
 }
 console.log('4 real-time exits passed');
 console.log(tests.length,'motion hits and',tests.filter(t=>t.exit).length,'reopens',errors.length,'errors',JSON.stringify(errors.slice(0,3)));
 assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
