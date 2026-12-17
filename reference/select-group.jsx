import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Select} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.events=[];
window.show=({dark,rtl})=>{
 const theme=dark?webDarkTheme:webLightTheme;
 root.render(<FluentProvider dir={rtl?"rtl":"ltr"} theme={theme} style={{height:370,background:theme.colorNeutralBackground2}}>
 {["Source","Destination"].map((label,i)=>
 <Select key={label} aria-label={label} onChange={(_,d)=>events.push(d.value)}
 style={{position:"absolute",left:24+272*i,top:24,width:248}}>
 <optgroup label="Unavailable" disabled><option value="a">Archive</option></optgroup>
 <optgroup label="Local"><option value="b">Design</option><option value="c" disabled>Draft</option><option value="d">Review</option></optgroup>
 <optgroup label="Cloud" disabled><option value="e">Remote</option><option value="f">Backup</option></optgroup>
 <optgroup label="Shared"><option value="g">Approved</option><option value="h">Released</option></optgroup>
 </Select>)}
 </FluentProvider>);
};
