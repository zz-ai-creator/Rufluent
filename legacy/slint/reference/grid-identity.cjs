const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const source=`
import { TableRecord } from "../base/table.slint";
import { RTableRowIdContextProvider, RColumnIdContextProvider } from "../base/data-grid.slint";
export component Lookup inherits Window {
    width: 416px; height: 120px;
    in property <[TableRecord]> rows;
    in property <[string]> ids;
    in property <int> hint: -1;
    in property <bool> rtl;
    in property <bool> sized;
    out property <int> ri: r.index;
    out property <int> ci: c.index;
    out property <string> name: r.record.id;
    out property <bool> selected: r.record.selected;
    out property <length> left: c.x;
    out property <length> span: c.width;
    r := RTableRowIdContextProvider { rows: root.rows; row-index: root.hint; row-id: "B"; }
    c := RColumnIdContextProvider {
        column-ids: root.ids; column-id: "file"; column-index: root.hint;
        available: 390px; rtl: root.rtl;
        boxes: root.sized ? [{offset:0px,span:150px},{offset:150px,span:140px},{offset:290px,span:100px}] : [];
    }
}`;
const ui=new (slint.loadSource(source,path.resolve(__dirname,'../gallery/grid-identity.slint'),{style:'fluent'}).Lookup)();
const rows=new slint.ArrayModel([]),ids=new slint.ArrayModel([]);
ui.rows=rows;ui.ids=ids;
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function check(ri,ci,left,span,selected=false){
 await wait(110);
 assert.deepEqual([ui.ri,ui.ci,ui.name,ui.selected,ui.left,ui.span],[ri,ci,ri<0?'':'B',selected,left,span]);
}
async function test(){
 await check(-1,-1,0,0);
 for(const id of ['A','B','C'])rows.push({id,selected:id==='B'});
 for(const id of ['user','file','state'])ids.push(id);
 await check(1,1,130,130,true);
 ui.hint=1;ui.sized=true;await check(1,1,150,140,true);
 ui.rtl=true;await check(1,1,100,140,true);
 rows.setRowData(1,{id:'A'});rows.setRowData(0,{id:'B',selected:true});
 ids.setRowData(1,'state');ids.setRowData(2,'file');
 await check(0,2,0,100,true);
 rows.remove(0,1);ids.remove(2,1);ui.rtl=false;await check(-1,-1,0,0);
 rows.push({id:'B'});ids.push('file');await check(2,2,290,100);
 ui.rows=new slint.ArrayModel([{id:'B',selected:true}]);ui.ids=new slint.ArrayModel(['file']);
 await check(0,0,0,390,true);
 const many=new slint.ArrayModel(Array.from({length:97},(_,i)=>({id:'r'+i})));
 ui.rows=many;ui.hint=-1;
 await check(-1,0,0,390);
 let previous=-1;
 for(const index of [31,32,95,96,7,8,63,64]){
  if(previous>=0)many.setRowData(previous,{id:'r'+previous});
  many.setRowData(index,{id:'B',selected:true});
  await check(index,0,0,390,true);
  previous=index;
 }
 many.remove(32,65);await check(-1,0,0,390);
 console.log('Grid identity passed 18 model states');
}
ui.show();slint.runEventLoop();
test().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{ui.hide();slint.quitEventLoop()});
