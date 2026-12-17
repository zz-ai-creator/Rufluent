const path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui');
const source=`
import { TableSelection } from "../base/table.slint";
import { RDataGridCell,RDataGridSelectionCell,RDataGridHeaderCell } from "../base/data-grid.slint";
export component CellTest inherits Window {
    width: 320px; height: 172px;
    in property <bool> header;
    in property <bool> single;
    in property <bool> all;
    in property <bool> some;
    in property <bool> selected;
    in property <bool> sortable;
    in property <bool> comparable;
    in property <bool> sized;
    out property <bool> checked: select.checked;
    out property <bool> mixed: select.mixed;
    out property <bool> shown: select.visible;
    out property <bool> can-sort: caption.sortable;
    out property <length> span: cell.width;
    out property <string> label: cell.value.text;
    out property <string> recorded;
    out property <string> enter: Key.Return;
    caption := RDataGridHeaderCell {
        x: 0px; y: 0px; width: 200px; height: 32px; label: "Owner"; column: 1;
        grid-sortable: root.sortable; comparable: root.comparable;
        sort(i,d) => { root.recorded += "sort" + i; }
    }
    select := RDataGridSelectionCell {
        x: 0px; y: 44px; height: 44px; selection: root.single ? TableSelection.single : TableSelection.multiple;
        header: root.header; row-selected: root.selected; all-selected: root.all; some-selected: root.some;
        change(v) => { root.recorded += (v ? "+" : "-"); }
    }
    cell := RDataGridCell {
        x: 0px; y: 100px; height: 44px; column: 1; available: 320px;
        cells: [{text:"Design"},{text:"Mia"}]; focus-mode: group;
        boxes: root.sized ? [{span:190px},{span:130px}] : [];
        activate => { root.recorded += "cell"; }
        enter-group => { root.recorded += "group"; }
    }
}`;
const ui=new (slint.loadSource(source,path.resolve(__dirname,'test-cells.slint'),{style:'fluent',quiet:true}).CellTest)();
function click(y){
 const position={x:22,y};
 for(const type of ['pointer-pressed','pointer-released'])ui.window.dispatchEvent({type,button:'left',position});
}
ui.show();
try{
 ui.window.dispatchEvent({type:'window-active-changed',active:true});
 assert.equal(ui.label,'Mia');assert.equal(ui.span,160);ui.sized=true;assert.equal(ui.span,130);
 for(const sortable of [false,true])for(const comparable of [false,true]){
  Object.assign(ui,{sortable,comparable});assert.equal(ui.can_sort,sortable&&comparable);click(16);
 }
 assert.equal(ui.recorded,'sort1');
 ui.header=true;ui.some=true;assert(ui.mixed&&!ui.checked);click(66);
 ui.all=true;assert(!ui.mixed&&ui.checked);click(66);
 ui.single=true;assert(!ui.shown);click(66);
 ui.header=false;ui.selected=true;assert(ui.shown&&ui.checked);click(66);
 click(120);
 for(const type of ['key-pressed','key-released'])ui.window.dispatchEvent({type,text:ui.enter});
 assert.equal(ui.recorded,'sort1+-+cellgroup');
 console.log('Standalone cells passed',ui.recorded);
}finally{ui.hide()}
