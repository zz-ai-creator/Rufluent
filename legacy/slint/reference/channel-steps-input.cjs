const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const pointer=process.argv.includes('--pointer');
const cases=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../.local/channel-steps',pointer?'pointer.json':'steps.json'),'utf8'));
const keys=['LeftArrow','RightArrow','UpArrow','DownArrow','Home','End','PageUp','PageDown']
 .map(k=>'out property <string> k'+k+': Key.'+k+';').join(' ');
const file=path.resolve(__dirname,'../gallery/channel-steps.slint');
const channels=['hue','saturation','value','alpha','alpha'];
const sliders=channels.map((channel,i)=>`
 slider${i} := ${i>=3?'RAlphaSlider':'RColorSlider'} {
  x: root.vertical ? (root.rtl ? 340px - ${i} * 52px : 40px + ${i} * 52px) : 40px;
  y: root.vertical ? 40px : 40px + ${i} * 36px;
  width: root.vertical ? 20px : 320px;
  rtl:root.rtl; vertical:root.vertical; step:root.step;
  controlled:true; model:root.model;
  ${i===1||i===2?'channel:ColorChannel.'+channel+';':''}
  ${i===4?'transparency:true;':''}
  color-change(c) => { root.model=c; root.events += 1; }
 }`).join(' ');
const {Probe}=slint.loadSource(`
import { RColorSlider, RAlphaSlider, Hsva, ColorChannel } from "../base/channels.slint";
export component Probe inherits Window {
 ${keys}
 width: 400px; height: 360px;
 out property <bool> focused: [${channels.map((_,i)=>'slider'+i+'.has-focus')}][idx];
 in property <bool> rtl;
 in property <bool> vertical;
 in property <float> step;
 in property <int> idx;
 out property <int> events;
 out property <float> actual: [${channels.map((_,i)=>'slider'+i+'.range-value')}][idx];
 out property <Hsva> model: {h:216,s:0.65,v:0.8,a:0.42};
 public function start() {
  ${channels.map((_,i)=>'if idx == '+i+' { slider'+i+'.focus(); }').join(' ')}
 }
 ${sliders}
}`,file,{style:'fluent'});
assert.equal(cases.length,16);
for(const step of [1,2.5,7,40])for(const rtl of [false,true])for(const vertical of [false,true]){
 assert.ok(cases.some(c=>c.step===step&&c.rtl===rtl&&c.vertical===vertical));
}
let total=0;
const errors=[];
for(const c of cases){
 const ui=new Probe();
 ui.step=c.step;ui.rtl=c.rtl;ui.vertical=c.vertical;
 ui.window.dispatchEvent({type:'window-active-changed',active:true});

 let position;
 assert.equal(c.steps.length,pointer?105:c.step===1&&!c.rtl&&!c.vertical?464:60);
 let expected=0;
 for(const [index,s] of c.steps.entries()){
  if(pointer)assert.equal(s.i,Math.floor(index/21));
  expected+=s.changes.length;
  assert.equal(s.events,expected);
  if(s.changes.length===2){
   assert.deepEqual(s.changes.map(e=>e[1]),['input','change']);
   assert.deepEqual(s.changes[0][3],s.changes[1][3]);
  }
  ui.idx=s.i;
  if(s.key==='initial')ui.start();
  if(pointer){
   assert.equal(s.length,c.vertical?280:320);
   assert.ok(s.changes.every(e=>e[1]===(s.key==='up'?'change':'input')));
   if(s.key!=='up'){
    position={x:c.vertical?(c.rtl?350-s.i*52:50+s.i*52):40+s.offset,y:c.vertical?40+s.offset:56+s.i*36};
    ui.window.dispatchEvent({type:'pointer-moved',position});
   }
   if(s.key!=='move')ui.window.dispatchEvent({type:s.key==='down'?'pointer-pressed':'pointer-released',position,button:'left'});
   assert.equal(ui.focused,s.focused);
  }else if(s.key!=='initial'){
   const text=ui['k'+s.key.replace(/^Arrow(.+)$/,'$1Arrow')];
   for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text});
  }
  const {h,s:sat,v,a}=ui.model;
  if(ui.events!==s.events||Math.abs(ui.actual-s.value)>0.0001||
    [h,sat,v,a].some((x,i)=>Math.abs(x-s.model[i])>0.0001)){
   errors.push([s.offset,c.step,c.rtl,c.vertical,s.i,s.key,s.value,ui.actual,s.events,ui.events]);break;
  }
  total++;
 }
}
console.log(total,'states passed',errors.length,'failures',errors.slice(0,6));
assert.equal(errors.length,0);
