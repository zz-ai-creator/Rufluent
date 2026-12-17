import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,Checkbox,Switch} from "@fluentui/react-components";
import {themes} from "./gallery-themes.js";
const root=createRoot(document.getElementById("root"));
window.show=({scheme,rtl})=>flushSync(()=>root.render(
 <FluentProvider theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:560}}>
 {Array.from({length:20},(_,n)=>{
  const i=Math.floor(n/4),j=n%4,Control=i<2?Checkbox:Switch;
  const size=i<2?(j%2?"large":"medium"):(j%2?"small":"medium");
  return <Control key={n} required={j>=2} label={j>=2?"Preview":"Enable live preview for selected objects"}
    size={size} labelPosition={["after","before","after","before","above"][i]}
    style={{position:"absolute",left:200*j+8,top:112*i+8,width:178}}/>;
 })}
 </FluentProvider>
));
