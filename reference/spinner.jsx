import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Spinner,tokens} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,id,label="Loading"})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={scheme!=null?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:768}} data-id={id}>
 {["extra-tiny","tiny","extra-small","small","medium","large","extra-large","huge"].map((size,i)=>
 ["after","after","before","above","below","after"].map((pos,j)=>
 <Spinner key={id+"-"+i+"-"+j} size={size} appearance={j===5?"inverted":"primary"} label={j?label:undefined} labelPosition={pos}
 style={{position:"absolute",left:j*160,top:i*96,width:160,height:96,background:j===5?(scheme===6?"#000":tokens.colorBrandBackground):"transparent"}}/>))}
 </FluentProvider>);
