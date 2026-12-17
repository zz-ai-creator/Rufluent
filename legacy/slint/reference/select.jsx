import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Select} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.events=[];
window.show=({dark,rtl,controlled,skipFirst})=>{
 const theme=dark?webDarkTheme:webLightTheme;
 root.render(<FluentProvider key={String(controlled)+String(skipFirst)} dir={rtl?"rtl":"ltr"} theme={theme} style={{height:540,background:theme.colorNeutralBackground2}}>
 {["outline","underline","filled-lighter","filled-darker"].map((appearance,i)=>Array.from({length:9},(_,j)=>
 <Select key={i+"-"+j} value={controlled?"a":undefined} appearance={appearance} size={["small","medium","large"][j%3]} aria-label="Status"
 aria-invalid={j>=3&&j<6} disabled={j>=6} onChange={(_,d)=>events.push(d.value)}
 style={{position:"absolute",left:i*216+12,top:10+j*58,width:192}}>
 {["Design","Draft","Review","Ready","Approved","Archive"].map((name,k)=>
 <option key={k} disabled={k===1||(k===0&&skipFirst)} value={"abcdef"[k]}>{name}</option>)}
 </Select>))}
 </FluentProvider>);
};
