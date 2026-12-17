const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-toolbar.slint');
const utf8=require('../tools/utf8.cjs');
const keys={Tab:'Tab',Enter:'Return',ArrowRight:'RightArrow',ArrowLeft:'LeftArrow',ArrowDown:'DownArrow',Home:'Home',End:'End'};
const source=`
import {RToolbar,ToolItem} from "../base/toolbar.slint";
export component Probe inherits Window {
    width:500px; height:500px;
    in property <bool> rtl;
    in property <bool> vertical;
    in property <[ToolItem]> data;
    out property <string> log;
    out property <string> focuseditem: bar.focused && bar.index >= 0 && bar.index < data.length ? data[bar.index].value : "";
    ${Object.entries(keys).map(([k,v])=>'out property <string> k'+k+': Key.'+v+';').join(' ')}
    bar := RToolbar {
        rtl:root.rtl; vertical:root.vertical;
        items:root.data;
        command(i) => { root.log += self.items[i].value; }
    }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const rows=order=>Array.from(order,value=>({value,text:value,kind:value==='-'?'divider':'command',
 disabled:value==='d',disabled_focusable:value==='f'}));
async function run(){
 let checks=0;
 for(const inplace of [false,true])for(const mode of ['row','column','row-rtl','column-rtl']){
   const {rtl,vertical,steps}=utf8.json(path.resolve(__dirname,'../.local/toolbar/update-'+mode+'.json'));
   const ui=new Probe({rtl,vertical});
   const model=new slint.ArrayModel(rows('ab-dce'));
   ui.data=inplace?model:rows('ab-dce');
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(70);
   for(const {op,focus,log} of steps){
     if(op.startsWith('=')){
       const next=rows(op.slice(1));
       if(!inplace)ui.data=next;
       else{
         if(next.length<model.rowCount())model.remove(next.length,model.rowCount()-next.length);
         next.forEach((r,i)=>i<model.rowCount()?model.setRowData(i,r):model.push(r));
       }
     }else if(op==='down'||op==='up'){
       ui.window.dispatchEvent({type:op==='down'?'key-pressed':'key-released',text:' '});
     }else for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui['k'+op]});
     await wait(45);
     assert.deepEqual([ui.focuseditem,ui.log],[focus,log],JSON.stringify({inplace,mode,op,checks}));
     checks++;
   }
 }
 assert.equal(checks,408);
 // No timer tick between replacing the model and releasing Space.
 for(const inplace of [false,true])for(const keep of [false,true]){
   const ui=new Probe();
   const model=new slint.ArrayModel(rows('ab'));
   ui.data=inplace?model:rows('ab');
   const send=(type,text)=>ui.window.dispatchEvent({type,text});
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   await wait(60);
   send('key-pressed',ui.kTab);send('key-released',ui.kTab);
   send('key-pressed',' ');
   const next=rows('0123456789'+(keep?'a':'z')+'b');
   if(inplace)next.forEach((r,i)=>i<model.rowCount()?model.setRowData(i,r):model.push(r));
   else ui.data=next;
   send('key-released',' ');
   await wait(100);
   assert.deepEqual([ui.focuseditem,ui.log],keep?['a','a']:['',''],JSON.stringify({keep,inplace}));
 }
 console.log('4 immediate release cases passed');
 console.log(checks,'toolbar update steps passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
