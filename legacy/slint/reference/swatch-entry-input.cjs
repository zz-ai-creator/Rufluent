const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const cases=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../.local/swatch-entry.json'),'utf8'));
const keys=['Shift','Tab','LeftArrow','RightArrow','Home','End','Space','Return','Escape']
 .map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const file=path.resolve(__dirname,'../gallery/swatch-entry.slint');
const {Entry}=slint.loadSource(`
import { RSwatchPicker, SwatchItem, SwatchFocusMode } from "../base/swatch.slint";
export component Entry inherits Window {
 ${keys}
 in property <[SwatchItem]> rows;
 in property <bool> tab;
 in property <bool> rtl;
 private property <string> events;
 out property <string> trace:(before.has-focus ? "before" : after.has-focus ? "after" :
    picker.focused && picker.current >= 0 ? rows[picker.current].value : "-") + "/" + picker.selected-value + "/" + events;
 public function start(reverse:bool) { if reverse { after.focus(); } else { before.focus(); } }
 before := FocusScope {}
 picker := RSwatchPicker {
  items:root.rows; rtl:root.rtl; selected-value:"C";
  focus-mode:root.tab ? SwatchFocusMode.tab : SwatchFocusMode.arrow;
  selection-change(v) => {root.events += v.value;}
 }
 after := FocusScope {}
}`,file,{style:'fluent'});
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function test(){
 const errors=[];
 let total=0;
 assert.equal(new Set(cases.map(c=>[c.mask,c.tab,c.rtl,c.reverse].join())).size,32);
 for(const c of cases){
  const ui=new Entry();
  ui.rows=['A','B','C','D'].map((value,i)=>({value,label:value,disabled:!!(c.mask&(1<<i))}));
  ui.tab=c.tab;ui.rtl=c.rtl;
  await wait(30);
  ui.window.dispatchEvent({type:'window-active-changed',active:true});
  ui.start(c.reverse);
  const send=(key,down)=>ui.window.dispatchEvent({type:down?'key-pressed':'key-released',text:ui['k'+key]});
  assert.equal(c.steps.length,c.mask===15?2:c.tab?34:36);
  let downKey='';
  for(const {key,state} of c.steps){
   const shift=key==='Shift+Tab';
   const [kind,name]=key.split(':');
   const raw=name||key;
   const k=shift?'Tab':raw==='Enter'?'Return':raw.replace(/^Arrow(.+)$/,'$1Arrow');
   if(shift)send('Shift',true);
   if(kind==='down'&&downKey===k)ui.window.dispatchEvent({type:'key-press-repeated',text:ui['k'+k]});
   else if(kind!=='up')send(k,true);
   if(kind==='down')downKey=k;
   if(kind==='up')downKey='';
   if(kind!=='down')send(k,false);
   if(shift)send('Shift',false);
   await wait(10);
   if(ui.trace!==state){errors.push([c.mask,c.tab,c.rtl,c.reverse,key,state,ui.trace]);break}
   total++;
  }
 }
 console.log(total,'steps passed',errors.length,'failures',errors.slice(0,4));
 assert.equal(errors.length,0);
}
slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
