import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,ProgressBar,Field} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:560}} data-id={id}>
 {["brand","error","warning","success"].map((color,i)=>Array.from({length:20},(_,j)=>
 <ProgressBar key={id+"-"+i+"-"+j} aria-label="Progress" color={color} shape={j%2?"square":"rounded"}
 thickness={j%4>=2?"large":"medium"} style={{position:"absolute",left:i*240+20,top:10+j*24,width:200}}
 value={[-1,0,0.01,0.005,0.25,0.333,0.5,0.75,1,2,40,75,0.5,0.25,4,0.7][j]}
 max={j===10||j===11?100:j===12?0:j===13?-1:j===14?8:1}/>))}
 {["none","error","warning","success"].map((validationState,i)=>
 <Field key={i} style={{position:"absolute",left:i*240+20,top:484,width:200}} label="Upload"
 validationMessage={["Processing","Failed","Retry","Saved"][i]} validationState={validationState}>
 <ProgressBar value={0.65} thickness="large"/>
 </Field>)}
 </FluentProvider>);
