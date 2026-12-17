import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {SearchBox,FluentProvider,webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.mount=(c,id)=>{
 let log="";
 let value=c.initial;
 const render=()=>flushSync(()=>root.render(<FluentProvider theme={webLightTheme} dir={c.rtl?"rtl":"ltr"}>
  <button key={"previous"+id} style={{position:"absolute",top:64}}>Previous</button>
  <form key={id} onSubmit={e=>{e.preventDefault();log+="|submit"}}>
   <SearchBox {...(c.controlled?{value}:{defaultValue:c.initial})} name={c.field} required={c.required} disabled={c.disabled} readOnly={c.locked}
    style={{position:"absolute",left:10,top:10,width:236}}
    onChange={(_,d)=>{
     log+="|edit="+d.value+(el===document.activeElement?"I":"D");
     if(c.state==="accept"||c.state==="transform"){
      value=c.state==="accept"?d.value:d.value+"!";
      render();
     }
    }} dismiss={c.dismissible?{onClick:()=>{log+="|clear"+(el===document.activeElement?"I":"D")}}:null}/>
  </form><button key={"next"+id} style={{position:"absolute",top:44}}>Next</button></FluentProvider>));
 render();
 const el=document.querySelector("input");
 const [previous,next]=document.querySelectorAll("button");
 (c.disabled?previous:el).focus();
 window.snapshot=()=>[el.value,el.willValidate&&el.validity.valueMissing,[...new FormData(el.form)],log,el===document.activeElement,el.form.contains(document.activeElement),document.activeElement===next,document.activeElement===previous,
  ...[el.selectionStart,el.selectionEnd].map(i=>new TextEncoder().encode(el.value.slice(0,i)).length)];
};
