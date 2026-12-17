import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Link,tokens} from "@fluentui/react-components";
import {BackgroundAppearanceProvider} from "@fluentui/react-shared-contexts";
const root=createRoot(document.getElementById("root"));
window.events=[];
window.show=dark=>root.render(<FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{height:288}}>
{[undefined,undefined,"inverted","brand"].map((value,i)=>
 <BackgroundAppearanceProvider value={value} key={i}><div style={{position:"absolute",left:180*i,width:180,height:288,background:i===3?tokens.colorBrandBackground:i===2?tokens.colorNeutralBackgroundInverted:"transparent"}}>
 {["Open guide","Learn more","View details","Unavailable","Read only","Inline link"].map((label,j)=>
 <Link key={j} href={[1,4,5].includes(j)?"#guide":undefined} as={j===2?"span":undefined}
 appearance={i===1?"subtle":"default"} disabled={j===3} disabledFocusable={j===4} inline={j===5}
 style={{position:"absolute",left:20,top:14+48*j,lineHeight:"20px"}}
 onClick={e=>{e.preventDefault();window.events.push(i*6+j)}}>{label}</Link>)}
 </div></BackgroundAppearanceProvider>)}</FluentProvider>);
