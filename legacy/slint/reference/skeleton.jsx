import {themes} from "./gallery-themes.js";
import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,Skeleton,SkeletonItem,SkeletonContextProvider} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
const sizes=[8,12,14,16,20,22,24,28,32,36,40,48,52,56,64,72,92,96,120,128];
window.show=({scheme,rtl,pulse,translucent,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={themes[scheme]} style={{height:720}} data-id={id}>
 <SkeletonContextProvider value={{animation:pulse?"pulse":"wave",appearance:translucent?"translucent":"opaque"}}>
 {sizes.map((size,i)=>
 <Skeleton aria-label="Loading" key={i+"-"+id} size={size} style={{position:"absolute",left:[8,232,488,800][Math.floor(i/5)],top:i%5*144+72-size/2,width:160+2*size,height:size}}>
 {["rectangle","square","circle"].map((shape,j)=>
 <div key={j} style={{position:"absolute",left:[0,152,160+size][j],width:j?size:144}}>
 <SkeletonItem shape={shape}/>
 </div>)}</Skeleton>)}
 </SkeletonContextProvider></FluentProvider>);
