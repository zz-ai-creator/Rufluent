const assert=require('node:assert/strict'),path=require('node:path');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),layout=require('../tools/text-layout.cjs')(slint);
const {Probe}=slint.loadSource(`
 import { RBody1 } from "../base/typography.slint";
 export component Probe inherits Window {
    width:240px; height:120px;
    in-out property <string> text <=> line.text;
    in-out property <[{kind:int,value:string}]> font-runs <=> line.font-runs;
    in-out property <[{kind:int,value:string}]> font-flow <=> line.font-flow;
    in-out property <[{left:length,top:length,extent:length}]> flow-boxes <=> line.flow-boxes;
    in property <float> column;
    in property <float> leading;
    in property <string> locale;
    line := RBody1 {
        x:0px; y:0px; width:root.column*1px; height:self.preferred-height;
        lang:root.locale; align:center; line-height:root.leading*1px;
    }
    out property <float> measured: line.height/1px;
    out property <string> current: line.accessible-label;
    out property <int> count: line.font-flow.length + line.flow-boxes.length + line.font-runs.length;
 }`,path.join(__dirname,'text-rebind.slint'),{style:'fluent',quiet:true});
const ui=new Probe();
const transitions=[
 ['Design 设计 2026',54,3],['Design 设计 2026',110,1],
 ['東京 Tokyo 42',68,2],['Studio',68,1],['',68,1],
 ['Studio 東京 Design lead',54,4],['東京',54,1],['Design 设计 2026',68,2]
];
let total=0;

for(const locale of ['zh-CN','ja-JP','en-US','ko-KR'])for(const lineHeight of [20,24]){
 for(const [text,width,lines] of transitions){
  Object.assign(ui,{column:width,leading:lineHeight,locale});
  layout.applyTo(ui,text,{width,lineHeight});
  assert.equal(ui.current,text);
  assert.equal(ui.count===0,!text.includes(' '));
  assert.equal(ui.measured,lines*lineHeight,JSON.stringify({locale,text,width,lineHeight}));
  total++;
 }
}
assert.equal(total,64);
console.log(total,'live text and column changes passed');
