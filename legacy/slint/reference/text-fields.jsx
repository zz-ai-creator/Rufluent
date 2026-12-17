import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,Input,Textarea,SearchBox} from "@fluentui/react-components";
import {themes} from "./gallery-themes.js";
const root=createRoot(document.getElementById("root"));
window.gallery=(scheme,rtl,single=false)=>{
 const Control=single==="search"?SearchBox:single?Input:Textarea;
 return flushSync(()=>root.render(
 <FluentProvider theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:600,background:themes[scheme].colorNeutralBackground2}}>
 {["outline","filled-darker","filled-lighter","filled-darker-shadow","filled-lighter-shadow",...(single?["underline"]:[])].map((appearance,i)=>
 Array.from({length:6},(_,j)=><Control key={i+"-"+j} size={["small","medium","large"][j%3]} appearance={appearance}
 disabled={j===4} aria-invalid={j===5} placeholder="Enter notes" defaultValue={j===3?"":single?"Preview":"Preview\nSecond line"}
 style={{position:"absolute",left:i*192+8,top:j*100+8,width:176}}/>))}
 </FluentProvider>));
};
window.formTrace=cases=>cases.map((c,i)=>{
 const Control=c.multi?Textarea:Input;
 flushSync(()=>root.render(<form key={i}><Control name={c.field} defaultValue={c.initial} required={c.required} readOnly={c.locked} disabled={c.disabled}/></form>));
 const form=document.querySelector("form"),el=form.elements[0];
 return [el.value,el.willValidate&&el.validity.valueMissing,[...new FormData(form)]];
});

window.resizeProbe=(resize,rtl,id,size)=>flushSync(()=>root.render(
 <FluentProvider theme={themes[0]} dir={rtl?"rtl":"ltr"}>
  <Textarea key={id} size={size} resize={resize} style={{position:"absolute",left:300,top:160}}/>
 </FluentProvider>));

window.intrinsicAreas=cases=>{
 flushSync(()=>root.render(<FluentProvider theme={themes[0]}>
  {cases.map(({size,cols,rows},i)=><Textarea key={i} size={size} cols={cols} rows={rows}
    style={{position:"absolute",left:0,top:0}}/>)}
 </FluentProvider>));
 return Array.from(document.querySelectorAll('.fui-Textarea'),el=>{
  const {width,height}=el.getBoundingClientRect();
  return [width,height];
 });
};
