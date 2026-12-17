const vmUtf8=require('../tools/utf8.cjs');
const slint=require('slint-ui'),path=require('path'),fs=require('fs'),assert=require('node:assert/strict');
const dir=path.resolve(__dirname,'../.local/menu-groups');
const ui=new (slint.loadFile(path.resolve(__dirname,'../gallery/only-menu-groups.slint'),{style:'fluent',quiet:true}).Groups)();
for(let i=0;i<36;i++){
 Object.assign(ui,vmUtf8.json(path.join(dir,i+'.json')));
 const ref=JSON.parse(vmUtf8.read(path.join(dir,i+'.boxes')));
 assert.equal(ui.linked,true);
 assert.deepEqual([ui.first_id,ui.second_id],ref.ids);
 assert.deepEqual([ui.indicated,ui.overridden,ui.sibling,ui.last],ref.flags);
}
console.log('36 context updates passed');
