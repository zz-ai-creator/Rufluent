// Optional Slint Node host adapter. No browser, Rust rebuild or font files required.
const path=require('node:path');
const {fontRuns}=require('./provider.cjs');

module.exports=function createTextLayout(slint){
 const {RTextMeasure}=slint.loadFile(path.resolve(__dirname,'../host/text-measure.slint'),{style:'fluent',quiet:true});
 const probe=new RTextMeasure();
 function layout(text,{width,lang="",fontSize=14,lineHeight=20,fontWeight=400,italic=false}){
  if(typeof text!=='string'||!Number.isFinite(width)||width<0||
     ![fontSize,lineHeight].every(v=>Number.isFinite(v)&&v>0)||
     !Number.isInteger(fontWeight)||fontWeight<1||fontWeight>1000||typeof italic!=='boolean')
   throw new TypeError('Expected text and finite Slint logical dimensions');
  const runs=fontRuns(text),flow=fontRuns(text,true),boxes=[];
  const data={text,runs,flow,boxes};
  if(!flow.length)return data;
  Object.assign(probe,{column:width,locale:lang,sizepx:fontSize,leading:lineHeight,weight:fontWeight,italic});
  const widths=new Map();
  let edge=0,row=0,gap=false;
  for(const part of flow){
   if(part.value===' '){
    gap=edge>0;
    boxes.push({left:edge,top:row,extent:edge});
    continue;
   }
   if(!part.kind&&!widths.has(part.value)){
    probe.word=part.value;
    widths.set(part.value,probe.advance);
   }
   const {left,top,right}=probe.place(edge,row,part.kind?probe.punctuation(part.value,edge,gap):widths.get(part.value),gap);
   boxes.push({left,top,extent:right});
   edge=right;row=top;gap=false;
  }
  for(let i=boxes.length-2;i>=0;i--)
   if(boxes[i].top===boxes[i+1].top)boxes[i].extent=boxes[i+1].extent;
  return data;
 }
 // Assign all four bindings on the same event-loop turn, including the empty models.
 layout.applyTo=(component,text,options)=>{
  const {runs,flow,boxes}=layout(text,options);
  Object.assign(component,{text,font_runs:new slint.ArrayModel(runs),
   font_flow:new slint.ArrayModel(flow),flow_boxes:new slint.ArrayModel(boxes)});
 };
 return layout;
};
