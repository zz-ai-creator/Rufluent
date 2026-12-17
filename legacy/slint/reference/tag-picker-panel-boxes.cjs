const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../gallery/only-tag-picker.slint');
const dir=path.resolve(__dirname,'../.local/tag-picker-panel');
const props=['panel-x','panel-y','width','panel-height','scroll-height'].map((v,i)=>'out property <float> dim'+i+':picker.'+v+'/1px;').join(' ');
const keys={ArrowDown:'DownArrow',ArrowUp:'UpArrow',Home:'Home',End:'End',PageUp:'PageUp',PageDown:'PageDown'};
const input=Object.entries(keys).map(([name,key])=>'out property <string> k'+name+':Key.'+key+';').join(' ')+
 'public function start(){picker.enter();} out property <int> current:picker.active; out property <float> scroll:picker.scroll-top/1px;';
const src=vmUtf8.read(file).replace('    title:',props+input+' title:');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).PickerDemo;
async function run(){
const results=[],steps=[];
for(const c of vmUtf8.json(path.join(dir,'tests.json'))){
 const ui=new Probe({preview:true,scheme:c.scheme,anchor_y:c.top,long_list:c.long,rtl:c.rtl,size:c.size});
 ui.window.dispatchEvent({type:'pointer-moved',position:{x:40,y:c.top===290?100:220}});
 ui.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
 await new Promise(resolve=>setTimeout(resolve,40));
 ui.window.dispatchEvent({type:"window-active-changed",active:true});
 const expected=c.boxes[0].slice(1,6),actual=expected.map((_,i)=>ui['dim'+i]);
 results.push({id:c.id,expected,actual,error:Math.max(...expected.map((v,i)=>Math.abs(v-actual[i])))});
 if(c.long){
  assert.equal(ui.current,c.beforeFocus,"before "+c.id);
  ui.start();
  assert.equal(ui.current,c.onFocus);
  for(const {key,state} of c.steps){
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui['k'+key]});
   await new Promise(resolve=>setTimeout(resolve,45));
   const actual=[ui.current,ui.scroll];
   steps.push({id:c.id,key,expected:state,actual,ok:state[0]===actual[0]&&Math.abs(state[1]-actual[1])<=1});
  }
 }
}
fs.writeFileSync(path.join(dir,'scroll.json'),JSON.stringify(steps,null,2));
const bad=steps.filter(r=>!r.ok);
console.log(steps.length,'key events',bad.length,'differences',bad.slice(0,3));
fs.writeFileSync(path.join(dir,'bounds.json'),JSON.stringify(results,null,2));
const errors=results.filter(r=>!(r.error<=1));console.log(results.length,errors.length,errors.slice(0,2));
assert.equal(errors.length,0);assert.equal(steps.length,324);assert.equal(bad.length,0);
 }
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
