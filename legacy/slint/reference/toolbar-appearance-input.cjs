const path=require('node:path'),assert=require('node:assert/strict'),utf8=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/toolbar.slint');
const tests=utf8.json(path.resolve(__dirname,'../.local/toolbar-themes/appearance.json'));
const source=utf8.read(file).replace('private property <color> icon-ink','out property <color> icon-ink')
 .replace('private property <color> ink: ink-track','out property <color> ink: ink-track')+`
export component Probe inherits Window {
    width:200px; height:100px;
    in property <ToolItem> data;
    in property <int> scheme;
    btn := RToolbarButton {
        x:0px; y:0px; item:root.data; theme-index:root.scheme; reduced-motion:true;
    }
    pure function rgba(c:color) -> string { return "" + c.red + "," + c.green + "," + c.blue + "," + c.alpha; }
    out property <string> paints: rgba(btn.background) + "|" + rgba(btn.ink) + "|" + rgba(btn.icon-ink);
}`;
const Probe=slint.loadSource(source,file,{style:'fluent',quiet:true}).Probe;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function rgba(css){
 const values=css.slice(css.indexOf('(')+1,-1).split(',').map(Number);
 return [...values.slice(0,3),Math.round((values[3]??1)*255)].join(',');
}
async function run(){
 const ui=new Probe(),errors=[];
 ui.window.dispatchEvent({type:'window-active-changed',active:true});
 const send=(type,x)=>ui.window.dispatchEvent({type,position:{x,y:12},button:'left'});
 let count=0;
 for(const {scheme,kind,appearance,disabled,checked,states} of tests){
   send('pointer-moved',180);
   ui.scheme=scheme;
   ui.data={kind:['command','toggle','radio'][kind],appearance,disabled,checked,text:'Save',icon_path:'M0 0H20V20H0Z'};
   for(const [i,state] of states.entries()){
     if(i===1)send('pointer-moved',12);
     if(i===2)send('pointer-pressed',12);
     await wait(10);
     const expected=state.map(rgba).join('|'),actual=ui.paints;
     if(expected!==actual)errors.push({scheme,kind,appearance,disabled,checked,i,expected,actual});
     count++;
   }
   if(!disabled){send('pointer-moved',180);send('pointer-released',180)}
 }
 console.log(count,'toolbar states',errors.length,'mismatches');
 if(errors.length)console.log(JSON.stringify(errors.slice(0,4)));
 require('node:fs').writeFileSync(path.resolve(__dirname,'../.local/toolbar-themes/appearance-errors.json'),JSON.stringify(errors));
 assert.equal(count,540);assert.equal(errors.length,0);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
