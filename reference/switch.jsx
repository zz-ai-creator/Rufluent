import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,Switch} from "@fluentui/react-components";
import {themes} from "./gallery-themes.js";
const root=createRoot(document.getElementById("root"));
window.show=({id,scheme,rtl,wide})=>flushSync(()=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:384}}>
 {Array.from({length:24},(_,n)=>{
  const i=Math.floor(n/4),j=n%4;
  return <Switch key={n} defaultChecked={!!(j%2)} disabled={j>1} label="Preview"
   size={i>=3?"small":"medium"} labelPosition={["after","before","above"][i%3]}
   style={{position:"absolute",left:j*160,top:i*64+4,width:wide?152:undefined}}/>;
 })}
 </FluentProvider>
));
