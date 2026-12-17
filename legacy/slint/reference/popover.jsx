import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Popover,PopoverTrigger,PopoverSurface,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
window.show=({dark,rtl,mode,appearance,size,controlled,external,delay,scroll,probe,noFocus,trap,outside,dual,surfaceLabel})=>root.render(
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:300}}>
 <Popover trapFocus={trap} closeOnFocusOutside={outside} unstable_disableAutoFocus={noFocus} open={controlled?external:undefined} mouseLeaveDelay={delay} closeOnScroll={scroll}
 onOpenChange={probe?((e,d)=>window.historyLog.push([e.type,d.open])):undefined} appearance={appearance} openOnHover={mode==="hover"} openOnContext={mode==="context"} size={size} withArrow positioning="below">
  <PopoverTrigger><Button style={{position:"absolute",left:200,top:32,width:120}}>Details</Button></PopoverTrigger>
  <PopoverSurface aria-label={surfaceLabel} style={{width:200,boxSizing:"border-box"}}>
   <Button style={{width:100}}>Action</Button>
   {dual&&<Button style={{width:100}}>Second</Button>}
  </PopoverSurface>
 </Popover>
 <Button style={{position:"absolute",left:380,top:235,width:100}}>Next</Button>
 {trap&&<Button style={{position:"absolute",left:380,top:190,width:100}}>Last</Button>}
 </FluentProvider>);
