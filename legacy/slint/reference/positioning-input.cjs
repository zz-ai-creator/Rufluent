const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/positioning');
const Probe=slint.loadFile(path.resolve(__dirname,'../gallery/only-positioning.slint'),{style:'fluent',quiet:true}).PositionGallery;
const ui=new Probe();
const rows=vmUtf8.json(path.join(dir,'tests.json')).map(({id,expected,...options})=>{
 Object.assign(ui,options);
 return {id,options,expected,popup:[ui.popup_left,ui.popup_top,ui.popup_span],actual:[ui.left,ui.top,ui.span]};
});
fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(rows,null,2));
const errors=rows.filter(r=>JSON.stringify(r.expected)!==JSON.stringify(r.actual)||JSON.stringify(r.popup)!==JSON.stringify(r.expected));
console.log(rows.length,errors.length,errors.slice(0,2));
assert.equal(rows.length,440);assert.equal(errors.length,0);
