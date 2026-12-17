const utf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/field.slint');
const messages=process.argv.includes('--messages');
const dir=path.resolve(__dirname,messages?'../.local/field-messages':'../.local/field-wrap'),tests=utf8.json(path.join(dir,'tests.json'));
const source=utf8.read(file).replace('    private property <length> required-x:', '    out property <length> required-x:').replace('    caption := RLabel {',`
    in property <int> ordinal;
    private property <bool> sample: Trace.sample;
    changed sample => {
        Trace.record(ordinal, [self.absolute-position.x/1px,self.absolute-position.y/1px,self.width/1px,self.height/1px,
          caption.absolute-position.x/1px,caption.absolute-position.y/1px,caption.width/1px,caption.height/1px,
          slot.absolute-position.x/1px,slot.absolute-position.y/1px,slot.width/1px,slot.height/1px,(caption.absolute-position.x + caption.required-x)/1px,
          (msg.absolute-position.x - (self.rtl ? 0px : icon-space))/1px,msg.absolute-position.y/1px,(msg.width + icon-space)/1px,msg.height/1px,
          status-icon.absolute-position.x/1px,status-icon.absolute-position.y/1px,status-icon.width/1px,status-icon.height/1px,
          note.absolute-position.x/1px,note.absolute-position.y/1px,note.width/1px,note.height/1px]);
    }
    caption := RLabel {`)+`
export global Trace {
    in-out property <bool> sample;
    callback record(int,[float]);
}
`+utf8.read(path.resolve(__dirname,'../gallery/only-field-wrap.slint')).replace(/^import .*$/gm,'')
 .replace('inherits Window {','inherits Window { out property <string> events;')
 .replace('for j in 3: RField {','for j in 3: RField { ordinal: i*3+j; label-clicked => {root.events += self.ordinal + ",";}');
const Labels=slint.loadSource(source,file,{style:'fluent',quiet:true}).WrapDemo;
const ui=new Labels(),data=new Map();
ui.Trace.record=(index,values)=>data.set(index,Array.from(values));
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function run(){
 // Exercise a live transition from long labels to the validation examples.
 await wait(100);
 ui.messages=messages;
 let events='',clicks=0;
 const rows=[];
 for(const test of tests){
  ui.horizontal=test.horizontal;ui.scheme=test.scheme;ui.rtl=test.rtl;
  await wait(80);
  data.clear();ui.Trace.sample=!ui.Trace.sample;
  for(let i=0;i<40&&data.size<9;i++)await wait(5);
  assert.equal(data.size,9);
  for(const [index,boxes] of test.boxes.entries()){
   const actual=data.get(index);
   const expected=['fui-Field','label-content','control'].flatMap(name=>boxes.find(b=>b[0]===name).slice(1));
   const mark=boxes.find(b=>b[0]==='fui-Label__required');
   if(mark)expected.push(mark[1]+(test.rtl?0:4));
   else actual.splice(12,1);
   if(messages)for(const name of ['fui-Field__validationMessage','fui-Field__validationMessageIcon','fui-Field__hint'])
    expected.push(...boxes.find(b=>b[0]===name).slice(1));
   else actual.splice(expected.length);
   assert.equal(actual.length,expected.length);
   const error=Math.max(...expected.map((x,i)=>Math.abs(actual[i]-x)));
   rows.push({id:test.id,index,expected,actual,error});
   const [x,y,w,h]=expected.slice(4,8);
   const position={x:x+w/2,y:y+h-5};
   for(const type of ['pointer-moved','pointer-pressed','pointer-released'])
    ui.window.dispatchEvent({type,position,button:'left'});
   events+=index+',';
   assert.equal(ui.events,events);
   clicks++;
  }
 }
 fs.writeFileSync(path.join(dir,'bounds.json'),JSON.stringify(rows,null,2));
 const worst=rows.reduce((a,b)=>a.error>b.error?a:b);
 console.log(clicks,'clicks, worst bounds',worst);
 assert.equal(clicks,324);
 assert(worst.error<=1/64);
}
ui.show();slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
