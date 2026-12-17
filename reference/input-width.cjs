const utf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/field.slint');
const icons=process.argv.includes('--icons');
const dir=path.resolve(__dirname,icons?'../.local/input-icons':'../.local/input-slots');
const tests=utf8.json(path.join(dir,'cases.json'));
const source=utf8.read(file)+`
export global Trace {
    in-out property <bool> sample;
    callback record(int,float);
}
`+utf8.read(path.resolve(__dirname,'../gallery/only-input-slots.slint')).replace(/^import .*$/gm,'')
.replace('width: 220px;', 'width: self.natural-width;')
.replace('for j in 3: RInput {',`for j in 3: RInput {
    private property <bool> sample: Trace.sample;
    changed sample => { Trace.record(i*3+j,self.width/1px); }`);
const ui=new (slint.loadSource(source,file,{style:'fluent',quiet:true}).InputSlotsDemo)();
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const data=new Map();
ui.Trace.record=(i,w)=>data.set(i,w);
async function run(){
 const rows=[];
 ui.icons=icons;
 for(const test of tests){
  ui.scheme=test.scheme;ui.rtl=test.rtl;ui.appearance=test.appearance;ui.disabled=test.disabled;
  await wait(20);
  data.clear();ui.Trace.sample=!ui.Trace.sample;
  for(let i=0;i<40&&data.size<9;i++)await wait(5);
  assert.equal(data.size,9);
  for(const [index,expected] of test.widths.entries()){
   const actual=data.get(index);
   rows.push({id:test.id,index,expected,actual,error:Math.abs(expected-actual)});
  }
 }
 fs.writeFileSync(path.join(dir,'widths.json'),JSON.stringify(rows));
 const failed=rows.filter(r=>!(r.error<=1/64));
 console.log(rows.length,'widths',failed.length,'differences',failed.slice(0,3));
 assert.equal(rows.length,1944);assert.equal(failed.length,0);
}
ui.show();slint.runEventLoop({quitOnLastWindowClosed:false});
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
