import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {Select, FluentProvider, webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,id)=>{
 const option=(o,i)=><option key={i} disabled={o.disabled} value={o.value}>{o.label}</option>;
 let events=[];
 const render=()=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme}><form key={id}>
  <button type="button" id="previous">Previous</button>
  <Select name={c.name} disabled={c.disabled} required={c.required} {...(c.controlled?{value:c.initial}:{defaultValue:c.initial})}
   onChange={(_,d)=>events.push(d.value)}>
   {c.options.map((o,i)=>o.group?<optgroup key={i} label="Group" disabled={o.group===2}>{option(o,i)}</optgroup>:option(o,i))}
  </Select>
  <button type="button" id="next">Next</button>
 </form></FluentProvider>));
 render();
 window.replaceOptions=patch=>{Object.assign(c,patch);render()};
 const el=document.querySelector("select");
 window.read=()=>[el.selectedIndex,el.value,el.selectedOptions[0]?.label??"",el.willValidate&&el.validity.valueMissing,[...new FormData(el.form)],events.length,events.join("|"),...(c.steps.length?[document.activeElement===el?"select":document.activeElement.id]:[]),...(c.popup?[el.matches(':open')]:[])];
 el.focus();
 return window.read();
};
