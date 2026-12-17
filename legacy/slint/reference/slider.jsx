import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,Slider} from "@fluentui/react-components";
import {themes} from "./gallery-themes.js";
const root=createRoot(document.getElementById("root"));
window.show=({id,scheme,rtl})=>{
 window.events=[];
 flushSync(()=>root.render(<FluentProvider key={id} theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:336}}>
 {Array.from({length:16},(_,n)=>{
  const i=n%8,vertical=n>=8;
  return <Slider key={n} aria-label={"Level "+n} vertical={vertical} disabled={i>=6}
   size={i%2?"small":"medium"} min={i===5?-1:0} max={i===5?1:100} step={[undefined,undefined,10,5,undefined,.125,undefined,10][i]}
   defaultValue={[0,100,40,65,37,-.25,50,80][i]} onChange={(_,data)=>window.events.push([n,data.value])}
   style={{position:"absolute",...(vertical?{left:284+i*44,top:44,width:i%2?24:32,height:248}:{left:12,top:8+i*40,width:248})}}/>;
 })}
 </FluentProvider>));
};
