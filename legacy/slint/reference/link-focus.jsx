import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,Link} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
window.show=({kind,disabled,reachable})=>{
 const events=[];
 root.render(<FluentProvider theme={webLightTheme}>
   <Link as={kind==="anchor"?"a":kind} href={kind==="anchor"?"#guide":undefined}
    disabled={disabled} disabledFocusable={reachable}
    style={{position:"absolute",left:20,top:20,width:120,height:24}}
    onClick={e=>{e.preventDefault();events.push(e.currentTarget.getAttribute("href")??"")}}>Open guide</Link>
   <button style={{position:"absolute",top:80}}>Next</button>
 </FluentProvider>);
 window.read=()=>{
   const el=document.querySelector(".fui-Link");
   return [document.activeElement===el,el.hasAttribute("data-fui-focus-visible"),
     !disabled&&!reachable&&el.matches(":active"),events.slice()];
 };
};
