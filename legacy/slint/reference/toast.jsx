import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Toast,ToastTitle,ToastBody,ToastFooter,ToastTrigger,Link,tokens} from "@fluentui/react-components";
import {ToastContainerContextProvider as Context} from "./node_modules/@fluentui/react-toast/lib/contexts/toastContainerContext.js";
function Example({intent,i,inverted}){
 const [open,setOpen]=React.useState(true);
 const action=(text,prevent=false)=><ToastTrigger><Link onClick={e=>{window.events.push(text);if(prevent)e.preventDefault()}}>{text}</Link></ToastTrigger>;
 return open?<Context value={{intent,close:()=>{window.events.push("close");setOpen(false)}}}>
 <Toast appearance={inverted?"inverted":"default"} style={{position:"absolute",left:16+324*(i%2),top:16+158*Math.floor(i/2),width:292,boxSizing:"border-box"}}>
 <ToastTitle action={i===4?undefined:action("Dismiss")}>Workspace update</ToastTitle>
 {i!==4&&<ToastBody subtitle="Just now">Your changes are saved.</ToastBody>}
 {i!==4&&<ToastFooter>{action("Open",true)}{action("Undo")}</ToastFooter>}
 </Toast></Context>:null;
}
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,inverted,id})=>{
 window.events=[];
 root.render(<FluentProvider key={id} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:474,background:tokens.colorNeutralBackground2}}>
 {["info","success","warning","error",undefined,undefined].map((intent,i)=><Example key={i} {...{i,intent,inverted}}/>)}
 </FluentProvider>);
};
