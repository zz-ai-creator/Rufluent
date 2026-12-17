import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,Text,webLightTheme,webDarkTheme} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
window.show=({family,scheme})=>{
 const font=["base","monospace","numeric"][family];
 root.render(<FluentProvider theme={scheme?webDarkTheme:webLightTheme} style={{height:520}}>
 {["regular","medium","semibold","bold"].map((weight,i)=>
 <div key={weight} style={{position:"absolute",left:12+i*236,top:12,width:228,display:"flex",flexDirection:"column",gap:6}}>
 {Array.from({length:10},(_,j)=><Text key={j} block wrap={false} font={font} size={(j+1)*100} weight={weight}>Ag 12</Text>)}
 <Text block wrap={false} font={font} italic={i===0} underline={i===1||i===3} strikethrough={i>=2} align={["start","center","center","end"][i]}>Fluent 123</Text>
 <Text block wrap={false} truncate font={font}>ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789</Text>
 </div>)}
 </FluentProvider>);
};
