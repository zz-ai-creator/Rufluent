import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {Rating,FluentProvider,webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,id)=>{
 const events=[];
 const render=()=>{
 const props=c.controlled?{value:c.initial}:{defaultValue:c.initial};
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={c.rtl?"rtl":"ltr"}>
  <form key={id}><Rating name={c.auto?undefined:"评分"} {...props} max={c.max} step={c.half?0.5:1}
    onChange={(_,d)=>events.push(d.value)}/></form>
 </FluentProvider>));
 };
 render();
 const inputs=[...document.querySelectorAll('input')];
 window.patch=patch=>{Object.assign(c,patch);render()};
 const form=inputs[0].form;
 window.read=()=>{
 const inputs=[...form.querySelectorAll('input')];
 return [inputs.findIndex(el=>el===document.activeElement),Number(inputs.find(el=>el.checked)?.value??0),[...new FormData(form)],events.slice()];
 };
 return inputs.map(el=>{
  const {left,top,width,height}=el.getBoundingClientRect();
  return [left+width/2,top+height/2];
 });
};
