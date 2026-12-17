const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/tag-picker.slint');
const dir=path.resolve(__dirname,'../.local',process.argv.includes('--themes')?'tag-picker-themes':'tag-picker-wrap');
const cases=vmUtf8.json(path.join(dir,'tests.json'));
assert.equal(cases.length,process.argv.includes('--themes')?162:18);
const bindings=outer=>'out property <float> groupHeight: '+(outer?'picker.groupHeight':'group.height/1px')+';\n';
const entries=cases[0].initial.map(text=>'{text:'+JSON.stringify(text)+',value:'+JSON.stringify(text)+'}').join(',');
const tag=vmUtf8.read(path.join(path.dirname(file),'tag-core.slint'))
 .replace('    primary := Text {',`
    private property <bool> sample: Trace.sample; changed sample => { Trace.record(root.text,root.absolute-position.x/1px,root.absolute-position.y/1px,
        root.width/1px,root.height/1px,primary.absolute-position.x/1px,primary.width*primary.transform-scale/1px); }
    primary := Text {`);
const src='export global Trace { in-out property <bool> sample; callback record(string,float,float,float,float,float,float); }\n'+tag+
 vmUtf8.read(file).replace(/^import .*?(tag-core|scoped)\.slint";|^export \{ TagEntry \}/gm,'').replace('    control := RTagPickerControl',bindings(false)+'    control := RTagPickerControl')
 +vmUtf8.read(path.resolve(__dirname,'../gallery/only-tag-picker.slint')).replace(/^import (?!.*Fluent).*$/gm,'').replace('in-out property <[TagEntry]> initial: [];', 'in property <[TagEntry]> initial: ['+entries+'];').replace('    picker :=',bindings(true)+'    picker :=');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).PickerDemo;
const ui=new Probe(),rows=[];
let samples=new Map();
ui.Trace.record=(text,...coords)=>samples.set(text,coords);
slint.runEventLoop({quitOnLastWindowClosed:false});
async function compare(){
 for(const c of cases){
  assert.deepEqual(c.initial,cases[0].initial);
  ui.scheme=c.scheme;ui.rtl=c.rtl;ui.size=c.size;ui.field_width=c.width;
  assert(ui.groupHeight>0);
  samples.clear();
  ui.Trace.sample=!ui.Trace.sample;
  for(let n=0;n<40 && samples.size<c.initial.length;n++)await new Promise(resolve=>setTimeout(resolve,5));
  assert.equal(samples.size,c.initial.length);
  const tags=c.boxes.filter(b=>b[0]==='fui-Tag');
  const labels=c.labels;
  assert.equal(labels.length,c.initial.length);
  assert.equal(tags.length,c.initial.length);
  c.initial.forEach((text,i)=>{
   assert.equal(labels[i][0],text);
   const expected=[...tags[i].slice(1),...labels[i].slice(1)];
   const actual=samples.get(text);
   const error=Math.max(...expected.map((v,j)=>Math.abs(v-actual[j])));
   rows.push({id:c.id,text,expected,actual,error});
  });
 }
 fs.writeFileSync(path.join(dir,'labels.json'),JSON.stringify(rows,null,2));
 const worst=rows.reduce((a,b)=>a.error>b.error?a:b);
 console.log(rows.length,'tag and label layouts',worst);
 assert.equal(worst.error,0);
}
compare().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>slint.quitEventLoop());
