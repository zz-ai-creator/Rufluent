const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../gallery/only-toolbar.slint');
const source=`
import {RToolbar,ToolItem} from "../base/toolbar.slint";
export component Probe inherits Window {
    width:1600px; height:1600px;
    in property <bool> rtl;
    in property <bool> vertical;
    in property <[ToolItem]> data;
    out property <int> chosen: -1;
    out property <length> extent: vertical ? bar.preferred-height : bar.preferred-width;
    bar := RToolbar {
        x:0px; y:0px; rtl:root.rtl; vertical:root.vertical;
        width:self.preferred-width; height:self.preferred-height;
        items:root.data; controlled:true;
        selection(i,v) => { root.chosen=i; }
        command(i) => { root.chosen=i; }
    }
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const item=(name,i)=>({name,label:String(i),value:String(i),kind:name?'radio':'command'});
async function run(){
 let checks=0;
 for(const rtl of [false,true])for(const vertical of [false,true]){
   const ui=new Probe({rtl,vertical});
   const data=new slint.ArrayModel(Array.from({length:15},(_,i)=>item(i<11?'a':'b',i)));
   ui.data=data;
   ui.window.dispatchEvent({type:'window-active-changed',active:true});
   async function check(){
     ui.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
     if(data.rowCount()===15&&checks%112===0)assert.equal(ui.extent,480+(vertical?8:16));
     for(let frame=0;frame<5;frame++){
       await wait(20);
       ui.window.dispatchEvent({type:'pointer-moved',position:{x:1,y:1}});
     }
     const n=data.rowCount(),pad=(ui.extent-32*n)/2;
     assert.ok(pad===(vertical?4:8),JSON.stringify({rtl,vertical,n,pad}));
     for(let i=0;i<n;i++){
       const offset=pad+16+32*(rtl&&!vertical?n-i-1:i);
       const position=vertical?{x:18,y:offset}:{x:offset,y:18};
       for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
         ui.window.dispatchEvent({type,position,button:'left'});
       assert.equal(ui.chosen,i,JSON.stringify({rtl,vertical,n,i,position,checks}));
       checks++;
     }
   }
   await check();
   data.setRowData(4,item('',4));await check();
   data.setRowData(4,item('a',4));await check();
   data.setRowData(6,item('c',6));await check();
   data.remove(2,10);await check();
   data.push(item('b',5));await check();
   data.remove(0,data.rowCount());
   for(let i=0;i<41;i++)data.push(item('large',i));
   await check();
 }
 assert.equal(checks,448);
 console.log(checks,'dynamic toolbar targets passed');
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
