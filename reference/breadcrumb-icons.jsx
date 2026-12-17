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
window.show=({rtl,scheme})=>{
 events.length=0;
 flushSync(()=>root.render(<FluentProvider key={scheme} theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:240}}>
 {['small','medium','large'].map((size,i)=>
 <Breadcrumb key={size} aria-label={size} size={size} style={{position:'absolute',left:24,right:24,top:i*76+28}}>
 {['Home','Link','Disabled','Custom','Current'].map((label,j)=><React.Fragment key={label}>
 {j>0&&<BreadcrumbDivider/>}
 <BreadcrumbItem><BreadcrumbButton current={j===4} disabledFocusable={j===2} href={j===1?'#link':undefined}
 aria-label={label} icon={<HomeRegular/>} onClick={e=>{e.preventDefault();events.push(label)}}>
 {j===3?<span data-content="" style={{display:'inline-flex',gap:4,width:42,height:8,alignItems:'center'}}>
 <span style={{background:'currentColor',width:8,height:8,borderRadius:4}}/>
 <span style={{background:'currentColor',width:30,height:4,borderRadius:2}}/></span>:undefined}
 </BreadcrumbButton></BreadcrumbItem>
 </React.Fragment>)}</Breadcrumb>)}</FluentProvider>));
 return [...document.querySelectorAll('.fui-BreadcrumbButton,.fui-BreadcrumbDivider')].map(el=>{
  const b=el.getBoundingClientRect(),g=(el.querySelector('svg')||el).getBoundingClientRect();
  const child=el.querySelector('[data-content]')?.getBoundingClientRect();
  const css=getComputedStyle(el);
  return {x:b.x,y:b.y,w:b.width,h:b.height,glyph:g.width,gx:g.x-b.x,gy:g.y-b.y,
      cx:child?child.x-b.x:null,cy:child?child.y-b.y:null,
      color:css.color,disabled:el.getAttribute('aria-disabled'),current:el.getAttribute('aria-current')};
 });
};
