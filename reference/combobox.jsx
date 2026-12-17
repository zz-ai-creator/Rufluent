import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Combobox,Option,OptionGroup,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const names=["Design","Assets","Export","Review","Publish"];
window.show=({scheme,rtl,multi,freeform,id,top=20})=>{
 window.events=[];
 root.render(<FluentProvider key={id} theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:320}}>
  <Combobox aria-label="Files" placeholder="Choose a file" multiselect={multi} freeform={freeform}
    style={{position:'absolute',left:24,top,width:252}}
    onOptionSelect={(_,d)=>events.push(d.optionValue??'-')}>
   {names.map((n,i)=><Option id={'opt'+i} key={n} value={n} disabled={i===1}>{n}</Option>)}
  </Combobox>
  <Button style={{position:'absolute',top:264,left:96,width:108}}>Next</Button>
 </FluentProvider>);
};
