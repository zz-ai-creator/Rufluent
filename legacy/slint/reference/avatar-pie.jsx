import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,AvatarGroup,AvatarGroupItem,AvatarGroupPopover,partitionAvatarGroupItems} from "@fluentui/react-components";
import wide from "../gallery/wide.svg";
import tall from "../gallery/tall.svg";
const people=["Ada Lovelace","Grace Hopper","Alan Turing","Katherine Johnson"].map(name=>({name,color:"colorful"}));
const photos=[wide,tall,wide].map((src,i)=>({name:["wide","tall","wide"][i],image:{src}}));
createRoot(document.getElementById("root")).render(<FluentProvider dir={window.rtl?"rtl":"ltr"} theme={window.dark?webDarkTheme:webLightTheme} style={{height:560}}>
{[24,32,48,56,72,96].map((size,j)=>[1,2,3,4,5,6].map((n,i)=>{
 const items=i<4?people.slice(0,n):photos.slice(0,i-2);
 const {inlineItems,overflowItems}=partitionAvatarGroupItems({items,layout:"pie"});
 const item=(props,k)=><AvatarGroupItem key={k} {...props}/>;
 return <AvatarGroup key={j+"-"+i} layout="pie" size={size} style={{position:"absolute",left:12+104*i,top:[12,56,108,176,252,344][j]}}>
 {inlineItems.map(item)}<AvatarGroupPopover>{overflowItems.map(item)}</AvatarGroupPopover></AvatarGroup>
}))}</FluentProvider>);
