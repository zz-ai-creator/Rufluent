import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Toaster,Toast,ToastTitle,ToastBody,ToastFooter,ToastTrigger,Link,tokens,useToastController} from "@fluentui/react-components";
function Manager({limit,shortcut,pauseOnWindowBlur,defaultPriority}){
 const api=useToastController("examples");
 React.useEffect(()=>{
   window.api=api;
   window.events=[];
   window.add=(id,position,priority,timeout=-1,options={})=>api.dispatchToast(
    <Toast><ToastTitle action={<ToastTrigger><Link>Dismiss</Link></ToastTrigger>}>{id}</ToastTitle></Toast>,
    {toastId:id,position,priority,timeout,...options,intent:"info",onStatusChange:(_,e)=>window.events.push([id,e.status])});
   window.multi=(trigger,secondary,timeout)=>{
    window.actions=[];
    const link=(label,keep=false)=><ToastTrigger><Link onClick={e=>{window.actions.push(label);if(keep)e.preventDefault()}}>{label}</Link></ToastTrigger>;
    api.dispatchToast(<Toast>
      <ToastTitle action={trigger?link("Dismiss"):undefined}>Workspace update</ToastTitle>
      <ToastBody subtitle="Just now">Your changes are saved.</ToastBody>
      <ToastFooter>{link("Open",true)}{secondary&&link("Undo")}</ToastFooter>
    </Toast>,{toastId:"multi",intent:"info",position:"top",timeout});
   };
   window.ready=true;
 },[]);
 return <Toaster priority={defaultPriority} pauseOnWindowBlur={pauseOnWindowBlur} shortcuts={shortcut?{focus:e=>e.key==="F6"}:undefined} toasterId="examples" limit={limit}/>;
}
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,id,limit,shortcut,pauseOnWindowBlur,defaultPriority})=>{
 window.ready=false;
 root.render(<FluentProvider key={id} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:520,background:tokens.colorNeutralBackground2}}>
 {shortcut&&<button id="origin">Origin</button>}<Manager defaultPriority={defaultPriority} pauseOnWindowBlur={pauseOnWindowBlur} limit={limit} shortcut={shortcut}/>
 </FluentProvider>);
};
