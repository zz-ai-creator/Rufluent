import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {SpinButton,FluentProvider,webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,i)=>{
 const events=[];
 let submissions=0;
 const state=c.controlled?{value:c.initial}:{defaultValue:c.initial};
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme}>
  <form key={i} onSubmit={e=>{e.preventDefault();submissions++}}>
   <SpinButton pattern={c.pattern} minLength={c.min} maxLength={c.max} {...state} displayValue={c.display} name={c.field} required={c.required}
    input={{onInput:e=>events.push(["input",e.target.value]),onChange:e=>events.push(["change",e.target.value])}}
    onChange={(_,d)=>events.push(d.value===undefined?["display",d.displayValue]:["value",Math.fround(d.value)])}
    disabled={c.disabled} readOnly={c.locked} min={-10} max={10} step={0.25} stepPage={2}/>
  </form>
 </FluentProvider>));
 const el=document.querySelector("input");
 el.focus();
 let failures=0; el.addEventListener("invalid",()=>failures++);
 window.snapshot=()=>[el.value,el.willValidate&&el.validity.valueMissing,[...new FormData(el.form)],events.splice(0),el.willValidate,el.validity.tooShort,el.validity.customError,el.checkValidity(),failures,submissions,el.validity.patternMismatch];
};
