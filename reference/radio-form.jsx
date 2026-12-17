import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {Radio,RadioGroup,FluentProvider,webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,id)=>{
 const events=[];
 const props={name:"选项",disabled:c.disabled,required:c.required,onChange:(_,data)=>events.push(data.value)};
 if(c.autoName)delete props.name;
 if(c.controlled)props.value=c.initial;
 else props.defaultValue=c.initial;
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={c.rtl?"rtl":"ltr"}>
  <form key={id}><RadioGroup {...props}>
   {["","locked","夜航 😀","last"].map((value,i)=><Radio key={i} label={"Item "+i} value={value} disabled={c.all||i===1?true:undefined}/>)}
  </RadioGroup></form>
 </FluentProvider>));
 const form=document.querySelector("form"),buttons=[...form.querySelectorAll("input")];
 window.snapshot=()=>[form.checkValidity(),buttons.findIndex(el=>el.checked),[...new FormData(form)],events,buttons.indexOf(document.activeElement)];
 window.pick=i=>buttons[i].click();
};
