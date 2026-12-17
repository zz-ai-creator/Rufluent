// Use public RInput APIs and real Slint window events, isolated from the system pointer.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');
const dir=path.resolve(__dirname,'../.local/input-clicks');
fs.mkdirSync(dir,{recursive:true});
const exe=path.join(dir,'words.exe');
const value='one two three';
if(!process.argv[2]){
 execFileSync('rustc',['--edition','2021',path.resolve(__dirname,'../verify/input-words.rs'),'-o',exe]);
 for(const scale of [1,1.25,1.5,1.75,2])
  for(const mode of ['startup','runtime'])
   execFileSync(process.execPath,[__filename,String(scale),mode],{stdio:'inherit'});
}else run(Number(process.argv[2])).catch(e=>{console.error(e);process.exitCode=1});
async function run(scale){
 const [settings,[offsets,ends]]=execFileSync(exe,[value],{encoding:'utf8'}).trim().split(/\r?\n/).map(s=>JSON.parse(s));
 process.env.SLINT_BACKEND='winit-skia-software';
 const startup=process.argv[3]==='startup';
 if(startup)process.env.SLINT_SCALE_FACTOR=String(scale);
 else delete process.env.SLINT_SCALE_FACTOR;
 const slint=require('slint-ui');
 const source=`
 import { RInput } from "field.slint";
 import { RInputClickSettings } from "inputs.slint";
 export { RInputClickSettings }
 export component Demo inherits Window {
    width: 320px; height: 80px;
    in property <[int]> offsets;
    in property <[int]> ends;
    in property <string> original;
    out property <string> result: input.value;
    out property <float> scale: 1px/1phx;
    public function check(ms:int,dx:float,dy:float) -> bool {
        return RInputClickSettings.matches(ms*1ms,dx,dy);
    }
    input := RInput {
        x: 20px; y: 20px; width: 280px; height: 32px;
        value: root.original; segmented-text: root.original;
        word-boundaries: root.offsets; word-ends: root.ends;
    }
 }`;
 const Demo=slint.loadSource(source,path.resolve(__dirname,'../base/click-test.slint'),{style:'fluent',quiet:true}).Demo;
 const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms)),results=[];
 slint.runEventLoop({quitOnLastWindowClosed:false});
 try{
  for(const [config,dx,dy,delay,expected,change] of [
   [settings,0,0,20,true],[[5000,4,4],0,0,20,true],
   [[500,4,4],2,0,20,true],[[500,4,4],-3,0,20,false],
   [[500,8,2],3,0,20,true],[[500,8,2],0,2,20,false],
   [[500,2,8],0,-3,20,true],[[500,2,8],2,0,20,false],
   [[40,4,4],0,0,150,false],
   [[500,4,4],3,0,20,true,{settings:[500,8,4]}],
   [[500,8,4],3,0,20,false,{settings:[500,4,4]}],
   [[500,4,8],0,3,20,false,{settings:[500,4,4]}],
   [[500,4,4],0,3,20,true,{settings:[500,4,8]}],
   [[500,4,4],0,0,150,false,{settings:[40,4,4]}],
   [[40,4,4],0,0,150,true,{settings:[500,4,4]}],
   [[2000,4,4],0,0,40,false,{dpi:scale===2?1:2}],
   [[2000,4,4],0,0,40,true,{dpi:scale}],
   [[2000,4,4],0,0,40,false,{dpi:scale===2?1:2,roundTrip:true}],
   [[2000,4,4],1,0,40,true,{dpi:scale===2?1:2,restart:true}],
   [[2000,4,4],3,0,40,false,{dpi:scale===2?1:2,restart:true}]
  ]){
   if(startup===!!change)continue;
   const ui=new Demo({original:value,offsets,ends});
   try{
    const g=ui.RInputClickSettings;
    [g.interval_ms,g.width_px,g.height_px]=config;
    ui.show();await wait(60);
    if(!startup&&ui.scale!==scale)ui.window.dispatchEvent({type:'scale-factor-changed',scaleFactor:scale});
    assert.equal(ui.scale,scale);
    const [ms,w,h]=config;
    assert.equal(ui.check(ms,w/2,-h/2),true);
    assert.equal(ui.check(ms+1,0,0),false);
    assert.equal(ui.check(0,-w/2-1,0),false);
    assert.equal(ui.check(0,0,h/2+1),false);
    const click=(x,y)=>{
     for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
      ui.window.dispatchEvent({type,position:{x,y},button:'left'});
    };
    click(44,36);
    if(change?.settings)[g.interval_ms,g.width_px,g.height_px]=change.settings;
    if(change?.dpi){
     ui.window.dispatchEvent({type:'scale-factor-changed',scaleFactor:change.dpi});
     await wait(20);
     assert.equal(ui.scale,change.dpi);
     if(change.roundTrip){
      ui.window.dispatchEvent({type:'scale-factor-changed',scaleFactor:scale});
      await wait(20);
      assert.equal(ui.scale,scale);
     }
     if(change.restart)click(44,36);
    }
    await wait(delay);
    click(44+dx/ui.scale,36+dy/ui.scale);
    for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:'z'});
    results.push({scale,config,change,dx,dy,delay,expected,result:ui.result});
    if(expected)assert.equal(ui.result,'ztwo three');
    else {
     assert.equal(ui.result.length,value.length+1);
     assert.equal(ui.result.replace('z',''),value);
    }
   }finally{ui.hide()}
  }
 }finally{slint.quitEventLoop()}
 assert.equal(results.length,startup?9:11);
 fs.writeFileSync(path.join(dir,scale+(startup?'':'-runtime')+'.json'),JSON.stringify(results,null,2));
 console.log(scale,results.length,'click pairs',settings);
}
