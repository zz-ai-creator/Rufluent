import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,Checkbox} from "@fluentui/react-components";
import {themes} from "./gallery-themes.js";
const root=createRoot(document.getElementById("root"));
window.show=({id,scheme,rtl,wide})=>flushSync(()=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:384}}>
 {Array.from({length:48},(_,n)=>{
  const i=Math.floor(n/6),j=n%6;
  return <Checkbox key={n} defaultChecked={[false,true,"mixed"][j%3]} disabled={j>=3} label="Preview"
   size={i>=4?"large":"medium"} labelPosition={i%2?"before":"after"}
   shape={i%4>=2?"circular":"square"} style={{position:"absolute",left:j*128+6,top:i*48+6,width:wide?116:undefined}}/>;
 })}
 </FluentProvider>
));
