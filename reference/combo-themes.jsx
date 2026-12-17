import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Combobox,Dropdown,Option,OptionGroup,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({id,scheme,rtl,filled,dropdown})=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:656,background:themes[scheme].colorNeutralBackground2}}>
 {Array.from({length:36},(_,i)=>{
  const row=Math.floor(i/3),col=i%3;
  const Control=dropdown?Dropdown:Combobox;
  return <Control key={i} aria-label="Files" placeholder="Choose a file" disabled={col===2} aria-invalid={col===1}
    appearance={['outline','underline','filled-lighter','filled-darker'][Math.floor(row/3)]} size={['small','medium','large'][row%3]}
    defaultValue={filled?'Design':''} style={{position:'absolute',left:24+col*270,top:18+row*52,width:252}}>
   <Option>Design</Option><Option>Review</Option>
  </Control>
 })}
 </FluentProvider>);
