import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,List,ListItem,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,mode,composite,labels})=>{
 window.events=[];
 root.render(<FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:labels?520:220}}>
 <List aria-label="Files" navigationMode={composite?"composite":"items"} selectionMode={mode==="none"?undefined:mode}
 defaultSelectedItems={mode==="none"?[]:["2"]} onSelectionChange={(_,d)=>events.push("s"+Array.from(d.selectedItems).sort().join(""))}
 style={{position:"absolute",left:24,top:16,width:252}}>
 {(labels||["Design","Assets","Export","Review","Publish"]).map((text,i)=><ListItem key={i} value={String(i)}
 disabledSelection={i===1} onAction={e=>{events.push("a"+i);if(i===3)e.preventDefault()}}>{text}</ListItem>)}
 </List>
 <Button style={{position:"absolute",left:96,top:labels?466:168,width:108}}>Next</Button>
 </FluentProvider>);
};
