const utf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/field.slint');
const dir=path.resolve(__dirname,'../.local/label'),tests=utf8.json(path.join(dir,'tests.json'));
const source=utf8.read(file).replace('    caption := Text {',`
    in property <int> ordinal;
    private property <bool> sample: Trace.sample;
    changed sample => {
        Trace.record(ordinal, self.absolute-position.x/1px, self.absolute-position.y/1px,
            self.width/1px,self.height/1px,mark.absolute-position.x/1px,mark.width*mark.transform-scale/1px);
    }
    caption := Text {`)+`
export global Trace {
    in-out property <bool> sample;
    callback record(int,float,float,float,float,float,float);
}
`+utf8.read(path.resolve(__dirname,'../gallery/only-label.slint')).replace(/^import .*$/gm,'')
 .replace('inherits Window {','inherits Window { out property <string> events;')
 .replace('for j in 8: RLabel {','for j in 8: RLabel { ordinal: i*8+j; activate => {root.events += self.ordinal + ",";}');
const Labels=slint.loadSource(source,file,{style:'fluent',quiet:true}).Labels;
const ui=new Labels(),data=new Map();
ui.Trace.record=(index,...values)=>data.set(index,values);
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 let events='',clicks=0;
 const rows=[];
 for(const test of tests){
  ui.scheme=test.scheme;ui.rtl=test.rtl;
  data.clear();ui.Trace.sample=!ui.Trace.sample;
  for(let i=0;i<40&&data.size<24;i++)await wait(5);
  assert.equal(data.size,24);
  for(const [index,{box,mark}] of test.boxes.entries()){
   const actual=data.get(index),expected=box.slice();
   if(mark)expected.push(mark[0]+(test.rtl?0:4),mark[2]-4);
   const error=Math.max(...expected.map((x,i)=>Math.abs(actual[i]-x)));
   rows.push({id:test.id,index,expected,actual,error});
   const [x,y,w,h]=mark||box;
   const position={x:x+w/2,y:y+h/2};
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
    ui.window.dispatchEvent({type,position,button:'left'});
   if(index%4!==3)events+=index+',';
   assert.equal(ui.events,events);
   clicks++;
  }
 }
 fs.writeFileSync(path.join(dir,'bounds.json'),JSON.stringify(rows,null,2));
 const worst=rows.reduce((a,b)=>a.error>b.error?a:b);
 console.log(clicks,'clicks, worst bounds',worst);
 assert.equal(clicks,432);
 assert(worst.error<=1/64);
}
slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
