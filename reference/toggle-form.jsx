import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {Checkbox, Switch, FluentProvider, webLightTheme} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.trace=(cases)=>cases.map((c,id)=>{
 const Control=c.kind==="checkbox"?Checkbox:Switch;
 const props={name:c.name,required:c.required,disabled:!c.enabled,defaultChecked:c.initial};
 if(c.focusable)props.disabledFocusable=true;
 if(c.value!==undefined)props.value=c.value;
 flushSync(()=>root.render(<FluentProvider theme={webLightTheme}><form key={id}><Control {...props}/></form></FluentProvider>));
 const field=document.querySelector("input");
 const read=()=>[field.checked,field.indeterminate,field.willValidate && field.validity.valueMissing,[...new FormData(field.form)]];
 const result=[read()];
 field.click();result.push(read());
 field.click();result.push(read());
 return result;
});
