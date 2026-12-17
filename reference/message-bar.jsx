import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,MessageBar,MessageBarTitle,MessageBarBody,MessageBarActions,Button} from "@fluentui/react-components";
import {DismissRegular} from "@fluentui/react-icons";
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));
window.events=[];
window.show=({dark,rtl,scheme=+dark})=>{
 flushSync(()=>root.render(<FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:544}}>
 {Array.from({length:8},(_,i)=>
 <MessageBar key={i} intent={['info','success','warning','error'][i%4]} layout={i<4?'auto':'multiline'}
 shape={i%2?'square':'rounded'} icon={i===7?null:undefined}
 style={{position:'absolute',left:16,right:i<4?16:172,top:16+Math.min(i,4)*52+Math.max(0,i-4)*80}}>
 <MessageBarBody><MessageBarTitle>{['Update','Saved','Review','Failed'][i%4]}</MessageBarTitle>Project settings</MessageBarBody>
 {i!==2&&i!==6&&<MessageBarActions containerAction={<Button appearance="subtle" aria-label="Close" icon={<DismissRegular/>} onClick={()=>events.push('C'+i)}/>}>
 {i%4!==1&&<Button onClick={()=>events.push('O'+i)}>Open</Button>}
 </MessageBarActions>}
 </MessageBar>)}</FluentProvider>));
 return [...document.querySelectorAll('.fui-MessageBar')].map(el=>[el,...el.querySelectorAll('.fui-MessageBar__icon,.fui-MessageBarBody,.fui-MessageBarTitle,button')].map(n=>{
 const b=n.getBoundingClientRect();return [n.classList[0],b.x,b.y,b.width,b.height,n.getAttribute('aria-label')];
 }));
};
