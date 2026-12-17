const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-listbox-provider.slint');
const keys={PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {'+fields);
const standard=src.replaceAll('RListboxProvider','RListbox').replace('layout.preferred-height','self.preferred-height').replace(/layout := VerticalLayout [^]*?(?=option-select\()/,'');
const compile=source=>slint.loadSource(source,file,{style:'fluent',quiet:true}).ListboxExample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const dir=path.resolve(__dirname,'../.local/listbox-provider');
const tests=vmUtf8.json(require('node:path').resolve(__dirname,'../.local/listbox-provider/tests.json'));
async function test(Probe){
 let total=0;
 const measure=new Probe();
 measure.show();
 await wait(250);
 for(const c of tests){
  for(const k of ['scheme','rtl','multi','grouped'])measure[k]=c[k];
  await wait(60);
  assert.equal(measure.extent,c.steps[0].boxes[0][4],'height '+c.id);
 }
 measure.hide();
 for(const c of tests){
  const ui=new Probe({grouped:c.grouped,multi:c.multi,rtl:c.rtl,scheme:c.scheme}),send=e=>ui.window.dispatchEvent(e);
  for(const k of ['scheme','rtl','multi','grouped'])ui[k]=c[k];
  await wait(10);

  if(c.steps.length<2)continue;
  send({type:'window-active-changed',active:true});
  for(const [i,s] of c.steps.entries()){
   if(s.target){
    const [x,y]=s.target;
    const types={click:['pointer-moved','pointer-pressed','pointer-released'],move:['pointer-moved'],down:['pointer-pressed'],up:['pointer-released']};
    for(const type of types[s.key])send({type,position:{x,y},button:'left'});
   }else if(s.key!=='base'){
    const seq=s.key.split('+').map(k=>ui['k'+k]);
    for(const text of seq)send({type:'key-pressed',text});
    for(const text of seq.reverse())send({type:'key-released',text});
   }
   await wait(30);
   assert.equal(ui.state,['List',s.active,+s.focus,s.state,s.events].join('/'),c.id+' step '+i+' '+s.key);
   total++;
  }
 }
 console.log(tests.length,'heights',total,'interaction states');
 assert.equal(total,264);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
(async()=>{await test(compile(src));await test(compile(standard))})().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
