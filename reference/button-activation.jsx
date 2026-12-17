import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,Button,CompoundButton,ToggleButton} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
window.show=({kind,disabled,reachable})=>{
 const events=[];
 const Control=kind==="button"?Button:kind==="compound"?CompoundButton:ToggleButton;
 const props=kind==="controlled"?{checked:true}:kind==="checked"?{defaultChecked:true}:{};
 root.render(<FluentProvider theme={webLightTheme}>
   <Control id="subject" {...props} disabled={disabled} disabledFocusable={reachable}
    style={{position:"absolute",left:20,top:20,width:120,height:40}}
    onClick={e=>{
      events.push(e.currentTarget.getAttribute("aria-pressed")==="true"?"on":"off");
      if(kind==="prevent")e.preventDefault();
    }}>Open guide</Control>
   <button style={{position:"absolute",top:80}}>Next</button>
 </FluentProvider>);
 window.read=()=>{
   const el=document.querySelector("#subject");
   return [document.activeElement===el,el.hasAttribute("data-fui-focus-visible"),
     !disabled&&!reachable&&el.matches(":active"),events.slice(),el.getAttribute("aria-pressed")==="true",
     !disabled&&!reachable&&el.matches(":hover:active, :active:focus-visible")];
 };
};
