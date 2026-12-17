import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Persona} from "@fluentui/react-components";
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,compact,lines,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={scheme!=null?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:960}} data-id={id}>
 {["extra-small","small","medium","large","extra-large","huge"].map((size,i)=>
 ["after","before","below","after","before","below"].map((pos,j)=>
 <Persona key={id+"-"+i+"-"+j} size={size} textPosition={pos} textAlignment={j>=3?"center":"start"}
 name="Ada Lovelace" presenceOnly={!!compact} presence={{status:"available"}}
 secondaryText={lines>1?"Design lead":undefined} tertiaryText={lines>2?"Studio":undefined} quaternaryText={lines>3?"London":undefined}
 style={{position:"absolute",left:8+i*208,top:4+j*160,width:192}}/>))}
 </FluentProvider>);
