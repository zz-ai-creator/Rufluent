import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Listbox,Option,OptionGroup,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const names=["Design","Assets","Export","Review","Publish"];
window.show=({scheme,rtl,multi,grouped,id,manual=false,controlled=false})=>{
 window.events=[];
 window.changes=[];
 const rows=names.map((name,i)=><Option key={name} id={"item"+i} value={name} disabled={i===1}>{name}</Option>);
 root.render(<FluentProvider key={id} theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:340}}>
  <Listbox disableAutoFocus={manual} aria-label="Files" multiselect={multi} {...(controlled?{selectedOptions:["Export"]}:{defaultSelectedOptions:["Export"]})}
   style={{position:"absolute",left:24,top:16,width:252}} onOptionSelect={(_,d)=>{
    window.events.push(d.optionValue);
    window.changes.push(d.optionValue+":"+Number(d.selectedOptions.includes(d.optionValue)));
   }}>
   {grouped?<><OptionGroup label="Project">{rows.slice(0,3)}</OptionGroup><OptionGroup label="Actions">{rows.slice(3)}</OptionGroup></>:rows}
  </Listbox>
  <Button style={{position:"absolute",left:96,top:294,width:108}}>Next</Button>
 </FluentProvider>);
};
