import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Listbox,Option,OptionGroup,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
function Example({multi,grouped}){
 const [values,setValues]=React.useState(["8"]);
 const options=Array.from({length:12},(_,i)=><Option key={i} id={"item"+i} value={String(i)} disabled={i===1}>{"File "+(i+1)}</Option>);
 return <Listbox aria-label="Files" multiselect={multi} selectedOptions={values}
 style={{position:"absolute",left:24,top:16,width:252,height:164}}
 onOptionSelect={(_,d)=>{window.events.push(d.optionValue);if(d.optionValue!=="11")setValues(d.selectedOptions)}}>
 {grouped?["Project","Library","Recent"].map((label,k)=><OptionGroup label={label} key={label}>{options.slice(k*4,k*4+4)}</OptionGroup>):options}
 </Listbox>;
}
window.show=({dark,rtl,multi,grouped})=>{
 window.events=[];
 root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:340}}>
  <Example multi={multi} grouped={grouped}/>
  <Button style={{position:"absolute",left:96,top:294,width:108}}>Next</Button>
 </FluentProvider>);
};
