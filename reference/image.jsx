import {themes} from "./gallery-themes.js";
import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,Image} from "@fluentui/react-components";
import src from "../gallery/landscape.svg";
const root=createRoot(document.getElementById('root'));
window.show=async ({scheme, bordered, shadow, rtl, bitmap, alpha})=>{
 const theme=themes[scheme];
 flushSync(()=>root.render(<FluentProvider dir={rtl?"rtl":"ltr"} theme={theme} style={{height:708,backgroundImage:alpha?'repeating-linear-gradient(to right,#b7e3ff 0px 42px,#f7c4a9 42px 84px)':undefined}}>
 {['default','center','contain','cover','none'].map((fit,i)=>
 <div key={fit} style={{position:'absolute',left:i*168,width:168,textAlign:'center',lineHeight:'48px'}}>
 {fit[0].toUpperCase()+fit.slice(1)}
 {['square','rounded','circular','circular','rounded'].map((shape,j)=>
 <div key={j} style={{position:'absolute',top:64+j*132,width:j===3?96:136,height:96,left:j===3?36:16,display:'flex',alignItems:'flex-start',justifyContent:'center'}}>
 <Image src={bitmap?window.bitmap:src} block={j===4} alt="Mountain lake" shape={shape} fit={fit} bordered={bordered} shadow={shadow}
 style={{flexShrink:0}} width={j===4?80:j===1?undefined:j===3?96:136} height={(j===1&&i>0)||j===4?undefined:96}/>
 </div>)}</div>)}</FluentProvider>));
 await Promise.all([...document.images].map(el=>el.decode()));
 return [...document.images].map(el=>({...el.getBoundingClientRect().toJSON(),position:getComputedStyle(el).objectPosition}));
};
