import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Breadcrumb,BreadcrumbItem,BreadcrumbButton,BreadcrumbDivider} from "@fluentui/react-components";
import {HomeRegular} from "@fluentui/react-icons";
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));
window.events=[];
window.show=({dark,rtl,scheme=+dark})=>{
 flushSync(()=>root.render(<FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:240}}>
 {['small','medium','large'].map((size,i)=>
 <Breadcrumb key={size} aria-label={size} size={size} style={{position:'absolute',left:24,right:24,top:i*80+28-i*4}}>
 {['Home','Projects','Archive','Design'].map((label,j)=><React.Fragment key={label}>
 {j>0&&<BreadcrumbDivider/>}
 <BreadcrumbItem><BreadcrumbButton current={j===3} disabled={j===2} href={j===1?'#projects':undefined}
 icon={j===0?<HomeRegular/>:undefined} onClick={e=>{e.preventDefault();events.push(label)}}>{label}</BreadcrumbButton></BreadcrumbItem>
 </React.Fragment>)}</Breadcrumb>)}</FluentProvider>));
 return [...document.querySelectorAll('.fui-BreadcrumbButton,.fui-BreadcrumbDivider')].map(el=>{
 const s=getComputedStyle(el);
 return {x:el.getBoundingClientRect().x,w:el.getBoundingClientRect().width,c:s.color,weight:s.fontWeight,tab:el.tabIndex};
 });
};
