const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),file=path.resolve(__dirname,'../base/tag-picker.slint');
const dir=path.resolve(__dirname,'../.local',process.argv.includes('--themes')?'tag-picker-themes':'tag-picker-wrap');
const cases=vmUtf8.json(path.join(dir,'tests.json'));
const slots={
 fuiTagPickerControl:['control.x','control.y','control.width','control.height'],
 fuiTagPickerGroup:['group.x','group.y - control.tag-padding','group.width','control.group-height'],
 fuiTagPickerInput:['field.x','field.y','field.width','field.height']
};
const keys=Object.values(slots).flat();
const bindings=outer=>keys.map((expr,i)=>'out property <float> coord'+i+': '+(outer?'picker.coord'+i:'('+expr+')/1px')+';').join('\n');
const entries=cases[0].initial.map(text=>'{text:'+JSON.stringify(text)+',value:'+JSON.stringify(text)+'}').join(',');
const src=vmUtf8.read(file).replace('    control := RTagPickerControl',bindings(false)+'    control := RTagPickerControl')
 +vmUtf8.read(path.resolve(__dirname,'../gallery/only-tag-picker.slint')).replace(/^import (?!.*Fluent).*$/gm,'').replace('in-out property <[TagEntry]> initial: [];', 'in property <[TagEntry]> initial: ['+entries+'];').replace('    picker :=',bindings(true)+'    picker :=');
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).PickerDemo;
const ui=new Probe(),results=[];
for(const c of cases){
 ui.scheme=c.scheme;ui.rtl=c.rtl;ui.size=c.size;ui.field_width=c.width;
 assert.deepEqual(c.initial,cases[0].initial);
 Object.keys(slots).forEach((slot,j)=>{
  const expected=c.boxes.find(b=>b[0].replace('-','')===slot).slice(1);
  const actual=expected.map((_,i)=>ui['coord'+(j*4+i)]+[36,24,0,0][i]);
  results.push({id:c.id,slot,expected,actual,error:Math.max(...expected.map((v,i)=>Math.abs(v-actual[i])))});
 });
}
fs.writeFileSync(path.join(dir,'bounds.json'),JSON.stringify(results,null,2));
const bad=results.filter(r=>!(r.error<=1));
console.log(results.length,'bounds',bad.length,'mismatches',bad.slice(0,2));
assert.equal(bad.length,0);
