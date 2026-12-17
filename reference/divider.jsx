import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Divider} from "@fluentui/react-components";
const root=createRoot(document.getElementById('root'));
window.show=({dark,rtl,inset,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:640}} data-id={id}>
 {["default","brand","subtle","strong"].map((appearance,i)=>Array.from({length:24},(_,j)=>{
 const vertical=j>=12;
 const left=240*i+(vertical?8+j%4*56:12),top=vertical?240+Math.floor((j-12)/4)*128:6+j*19;
 return <div key={i+"-"+j} style={{position:"absolute",left,top,width:vertical?56:216,height:vertical?120:16,display:"flex"}}>
 <Divider vertical={vertical} appearance={appearance} inset={inset} alignContent={["start","center","end"][Math.floor(j/4)%3]}>
 {[undefined,"OR","Review",<div key="dot" style={{width:12,height:12,borderRadius:6,background:"currentColor"}}/>][j%4]}
 </Divider></div>
 }))}
 </FluentProvider>);
