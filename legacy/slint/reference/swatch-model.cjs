const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/swatch-model.slint');
const source=`
import { RSwatchPicker, SwatchItem } from "../base/swatch.slint";
export component ModelTest inherits Window {
 width: 480px; height: 144px;
 in property <[SwatchItem]> rows;
 in property <bool> controlled;
 out property <string> tab-key: Key.Tab;
 out property <int> cursor: picker.current;
 out property <string> selected: picker.selected-value;
 out property <string> events;
 public function request(i:int) { picker.activate(i); }
 picker := RSwatchPicker {
  items: root.rows; controlled: root.controlled; columns: 10;
  selection-change(v) => { root.events += v.value + "/"; }
 }
}`;
const ui=new (slint.loadSource(source,file,{style:'fluent'}).ModelTest)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function test(){
 await wait(150);
 assert.equal(ui.cursor,-1);
 const rows=new slint.ArrayModel(Array.from({length:36},(_,i)=>({value:String(i),label:String(i),disabled:i<25,empty:i===27})));
 ui.rows=rows;
 await wait(130);
 assert.equal(ui.cursor,25);
 ui.request(0);ui.request(27);ui.request(99);ui.request(-1);
 assert.equal(ui.events,'');
 ui.request(25);ui.request(25);assert.equal(ui.selected,'25');
 ui.controlled=true;ui.request(28);assert.equal(ui.selected,'25');
 assert.equal(ui.events,'25/25/28/');
 rows.remove(0,32);await wait(100);assert.equal(ui.cursor,0);
 rows.setRowData(0,{value:'32',disabled:true});await wait(100);assert.equal(ui.cursor,1);
 rows.remove(0,4);await wait(100);assert.equal(ui.cursor,-1);
 rows.push({value:'new',label:'New'});await wait(100);assert.equal(ui.cursor,0);
 ui.controlled=false;ui.request(0);assert.equal(ui.selected,'new');
 rows.setRowData(0,{value:'new',disabled:true});await wait(100);assert.equal(ui.cursor,-1);
 for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui.tab_key});
 rows.setRowData(0,{value:'new',disabled:false});await wait(100);assert.equal(ui.cursor,0);
 const blocked=new slint.ArrayModel(Array.from({length:36},(_,i)=>({value:String(i),disabled:true})));
 ui.rows=blocked;
 await wait(130);
 assert.equal(ui.cursor,-1);
 for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui.tab_key});
 await wait(30);
 blocked.setRowData(28,{value:'28',disabled:false});
 await wait(130);
 assert.equal(ui.cursor,28);
 console.log('Swatch model transitions passed');
}
slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{slint.quitEventLoop()});
