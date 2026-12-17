import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Persona,tokens} from "@fluentui/react-components";
const root=createRoot(document.getElementById('root'));
window.show=({dark,rtl,custom,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:1020}} data-id={id}>
 {[148,172,196,216,240].map((width,i)=>
 ["after","before","below","after"].map((pos,j)=>{
 const size=j===3?56:32;
 return <Persona key={id+"-"+i+"-"+j} size={j===3?"huge":"medium"} textPosition={pos} textAlignment={j%2?"center":"start"}
 name="Ada Augusta Lovelace" secondaryText="Lead designer for the team" tertiaryText="Digital design and research"
 quaternaryText="London United Kingdom"
 avatar={custom?{children:(_,p)=><span className={p.className} style={{display:"grid",placeItems:"center",width:size,height:size,background:tokens.colorBrandBackground,borderRadius:tokens.borderRadiusMedium}}><span style={{width:size/2,height:size/2,borderRadius:"50%",background:tokens.colorNeutralForegroundOnBrand}}/></span>}:undefined}
 style={{position:"absolute",left:[6,166,350,558,786][i],top:8+j*230,width}}/>}))}
 </FluentProvider>);
