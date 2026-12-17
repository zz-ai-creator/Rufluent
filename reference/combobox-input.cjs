const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-combobox.slint');
const keys={PageUp:'PageUp',PageDown:'PageDown',Backspace:'Backspace',Control:'Control',Shift:'Shift',Delete:'Delete',Tab:'Tab',ArrowDown:'DownArrow',ArrowUp:'UpArrow',ArrowRight:'RightArrow',
 ArrowLeft:'LeftArrow',Space:'Space',Enter:'Return',Escape:'Escape',Home:'Home',End:'End'};
const fields=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+': Key.'+key+';').join('\n');
const direction=process.argv.includes('--direction');
const partial=direction||process.argv.includes('--partial');
const editing=process.argv.includes("--editing");
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window { public function change-text(s:string) { box.input(s); box.move-to-end(); } public pure function backward() -> bool { return box.selection-backward(); } public pure function start() -> int { return box.selection-start-byte(); } public pure function finish() -> int { return box.selection-end-byte(); }'+fields);
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).ComboSample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 let count=0; const errors=[];
 for(const c of vmUtf8.json(require('node:path').resolve(__dirname,direction?'../.local/combo-direction/tests.json':partial?'../.local/combo-partial/tests.json':editing?'../.local/combo-editing/tests.json':'../.local/combobox/tests.json'))){
  const ui=new Probe();
  ui.RTextEditing.opposite_run=require("../host/editing.cjs").oppositeRun;
  ui.RTextEditing.grapheme_span=require("../host/editing.cjs").graphemeSpan;
  ui.RTextEditing.emoji_backspace=require("../host/editing.cjs").emojiBackspace;
  for(const k of ['scheme','multi','rtl','freeform'])ui[k]=c[k];
  const send=e=>ui.window.dispatchEvent(e);
  await wait(120);send({type:'window-active-changed',active:true});
  for(const [i,s] of c.steps.entries()){
   if(s.key.startsWith('insert:')){
    ui.change_text(s.key.slice(7));await wait(direction?1:partial?5:50);
   }else if(s.pointer){
    const [x,y]=s.pointer;
    for(const type of ['pointer-moved','pointer-pressed','pointer-released']){
     send({type,position:{x,y},button:'left'});await wait(40);
    }
   }else if(s.key!=='base'){
    const seq=s.key.split('+').map(k=>ui['k'+k]||k);
    for(const text of seq)send({type:'key-pressed',text});
    for(const text of seq.reverse())send({type:'key-released',text});
    await wait(direction?1:partial?5:50);
   }
   const range=partial?[ui.start(),ui.finish()]:[];
   const expected=partial?s.range.map(index=>Buffer.byteLength(s.text.slice(0,index))):[];
   if(direction){
    range.push(ui.backward()?'backward':'forward');
    expected.push(s.direction);
   }
   try{
    assert.deepEqual(range,expected);
    assert.deepEqual([ui.focused,ui.expanded,ui.value,ui.cursor,ui.events],[s.focus,s.open,s.text,s.active?+s.active.slice(3):-1,s.events],c.id+' step '+i+' '+s.key);
   }catch(error){
    if(!partial)throw error;
    errors.push([c.id,i,s.key,ui.value,s.text,range,expected]);
   }
   count++;
  }
 }
 if(partial){
  assert.equal(count,8*(1+10*(direction?34:54)));
  if(errors.length)for(const id of new Set(errors.map(e=>e[0])))console.log(errors.filter(e=>e[0]===id).slice(0,4));
  assert.equal(errors.length,0);
 }
 if(editing)assert.equal(count,284);
 console.log(count,'combobox states matched');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
