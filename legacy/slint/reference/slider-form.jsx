import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {Slider,FluentProvider,webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,i)=>{
 const events=[],sources=[];
 function Fixture(){
 const [current,setCurrent]=React.useState(c.initial);
 const record=(slot,value)=>{sources.push(slot);events.push(value);if(c.accept)setCurrent(value)};
 const onChange=(_,d)=>record("root",d.value);
 const input=c.slot==="distinct"?{onChange:e=>record("input",Number(e.target.value))}:c.slot==="shared"?{onChange}:undefined;
 const [seed,setSeed]=React.useState(c.initial);
 window.updateDefault=v=>flushSync(()=>setSeed(v));
 const state=c.controlled?{value:current}:{defaultValue:seed};
 return <FluentProvider theme={webLightTheme} dir={c.rtl?"rtl":"ltr"}>
  <form key={i}><Slider style={c.drag?{[c.vertical?"height":"width"]:240}:undefined} {...state} name={c.field} min={c.min} max={c.max} step={c.step} vertical={c.vertical}
   disabled={c.disabled} input={input} onChange={onChange}/></form>
 </FluentProvider>;
 }
 flushSync(()=>root.render(<Fixture key={i}/>));
 const el=document.querySelector("input");
 el.focus();
 window.snapshot=()=>[el.value,[...new FormData(el.form)],events.slice(),sources.slice()];
};
