const vmUtf8=require('../tools/utf8.cjs');
const path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-nav-edge.slint');
const keys={PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).NavEdge;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 const tests=vmUtf8.json(path.resolve(__dirname,'../.local/nav-edge/scroll.json'));
 let count=0;
 assert.equal(tests.length,12);
 const errors=[];
 for(const c of tests){
   assert.equal(c.steps.length,28);
   const ui=new Probe({mode:c.mode,rtl:c.rtl,small:c.small,end:c.end,dark:c.dark});
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(350);
   for(const s of c.steps){
     for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui['k'+s.key]});
     await wait(65);
     const expected=s.index?String(s.index):'';
     if(ui.pin_focus!==(s.pin?expected:"")||ui.current!==expected||Math.abs(ui.offset-s.offset)>1)errors.push([c.id,count,s.key,expected,s.offset,ui.current,ui.offset,s.pin,ui.pin_focus]);
     count++;
   }
 }
 console.log(count,'steps',errors.length,'differences',JSON.stringify(errors.slice(0,4)));
 assert.equal(count,336);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
