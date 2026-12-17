// Measure model publication to correct bindings, not frame presentation.
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const [variant,count,mode]=process.argv.slice(2);
const n=Number(count),slots=8;
assert([100,1000,5000].includes(n)&&['auto','hint'].includes(mode));
const indices=Array.from({length:slots},(_,i)=>Math.floor(i*(n-1)/(slots-1)));
const source=`
import { TableRecord } from "../base/table.slint";
import { RTableRowIdContextProvider } from "../base/data-grid.slint";
export component LookupCost inherits Window {
 width: 320px; height: 256px;
 in property <[TableRecord]> rows;
 in property <bool> reversed;
 ${indices.map((i,j)=>`r${j} := RTableRowIdContextProvider {
    rows: root.rows; row-id: "item-${i}"; row-index: ${mode==='hint'?'root.reversed ? '+(n-1-i)+' : '+i:'-1'};
    x: 0px; y: ${j*32}px; height: 32px; width: 320px;
    Text { text: r${j}.record.id + " @ " + r${j}.index; }
 }`).join('\n')}
 out property <string> trace: ${indices.map((_,j)=>'r'+j+'.record.id + "@" + r'+j+'.index').join(' + "," + ')};
}`;
const ui=new (slint.loadSource(source,path.resolve(__dirname,'../gallery/grid-cost.slint'),{style:'fluent',quiet:true}).LookupCost)();
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const rss=()=>process.memoryUsage.rss()/1048576;
const round=x=>Math.round(x*100)/100;
async function run(){
 const records=Array.from({length:n},(_,i)=>({id:'item-'+i}));
 const models=[new slint.ArrayModel(records),new slint.ArrayModel([...records].reverse())];
 ui.rows=new slint.ArrayModel(records.slice(0,8));
 await delay(350);global.gc();await delay(100);
 const base=rss(),times=[];
 for(let k=0;k<6;k++){
  const flip=k%2;
  const expected=indices.map(i=>'item-'+i+'@'+(flip?n-1-i:i)).join(',');
  const t=performance.now();
  ui.reversed=!!flip;ui.rows=models[flip];
  do{await delay(1)}while(ui.trace!==expected&&performance.now()-t<15000);
  times.push(round(performance.now()-t));
  assert.equal(ui.trace,expected);
  await delay(75);
 }
 global.gc();await delay(120);
 const end=rss();
 const data={variant,n,mode,slots,baseMiB:round(base),rssMiB:round(end),deltaMiB:round(end-base),firstMs:times[0],medianMs:times.slice(1).sort((a,b)=>a-b)[2],times};
 const dir=path.resolve(__dirname,'../.local/grid-cost');fs.mkdirSync(dir,{recursive:true});
 fs.writeFileSync(path.join(dir,[variant,n,mode].join('-')+'.json'),JSON.stringify(data));
 console.log(JSON.stringify(data));
}
ui.show();slint.runEventLoop();
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
