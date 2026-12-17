const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/combo-placement');
const Probe=slint.loadFile(path.resolve(__dirname,'../gallery/only-combobox.slint'),{style:'fluent',quiet:true}).ComboSample;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const ui=new Probe();
async function test(){
 const report=[];
 await wait(300);ui.show_list();
 for(const c of vmUtf8.json(require('node:path').resolve(__dirname,'../.local/combo-placement/tests.json'))){
  ui.rtl=c.rtl;ui.top=c.top;ui.viewport=c.height;
  await wait(95);
  assert.deepEqual([ui.list_top,ui.list_height],[c.rect.y,c.rect.height],'case '+c.id);
  report.push({viewport:c.height,anchor:c.top,reference:c.rect,top:ui.list_top,height:ui.list_height});
 }
 assert.equal(report.length,15);
 fs.writeFileSync(path.join(dir,'results.json'),JSON.stringify(report,null,2));
 console.log(report.length,'vertical placements matched');
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
