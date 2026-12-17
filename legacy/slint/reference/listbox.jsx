import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Listbox,Option,OptionGroup,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
const names=["Design","Assets","Export","Review","Publish"];
window.show=({dark,rtl,multi,grouped})=>{
 window.events=[];
 const rows=names.map((name,i)=><Option key={name} id={"item"+i} value={name} disabled={i===1}>{name}</Option>);
 root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:340}}>
  <Listbox aria-label="Files" multiselect={multi} defaultSelectedOptions={["Export"]}
   style={{position:"absolute",left:24,top:16,width:252}} onOptionSelect={(_,d)=>window.events.push(d.optionValue)}>
   {grouped?<><OptionGroup label="Project">{rows.slice(0,3)}</OptionGroup><OptionGroup label="Actions">{rows.slice(3)}</OptionGroup></>:rows}
  </Listbox>
  <Button style={{position:"absolute",left:96,top:294,width:108}}>Next</Button>
 </FluentProvider>);
};
