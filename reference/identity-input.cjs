const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/rendering');
const file=path.resolve(__dirname,'../gallery/only-identity.slint');
const src=vmUtf8.read(file).replace('inherits Window {','inherits Window {' +
 Array.from({length:64},(_,i)=>'id'+i+' := RId {} out property <string> value'+i+': id'+i+'.value;').join(' '));
const Probe=slint.loadFile(file,{style:'fluent',quiet:true}).IdentityGallery;
const ui=new Probe(),rows=[];
for(const c of vmUtf8.json(path.join(dir,'ids.json'))){
 ui.scope=c.scope;ui.override_id=c.overrideId;
 const actual=[ui.first,ui.second,ui.third,ui.last];
 assert.deepEqual(actual,c.expected);
 rows.push({...c,actual});
}
assert.equal(rows.length,5);
const Large=slint.loadSource(src,file,{style:'fluent',quiet:true}).IdentityGallery;
const large=new Large();
for(let i=0;i<64;i++)assert.equal(large['value'+i],'fui-_r_'+i.toString(32)+'_');
fs.writeFileSync(path.join(dir,'identity.json'),JSON.stringify(rows,null,2));
console.log('20 React IDs matched, 64 native sequence checks passed');
