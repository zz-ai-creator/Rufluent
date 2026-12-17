import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,SpinButton} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl})=>{
 window.events=[];
 flushSync(()=>root.render(<FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:448}}>
 {Array.from({length:32},(_,i)=>{
 const j=Math.floor(i/4);
 return <SpinButton key={i} size={j<4?'medium':'small'} appearance={['outline','underline','filled-darker','filled-lighter'][i%4]}
 style={{position:'absolute',left:20+i%4*168,top:16+j*54,width:144}}
 min={-1} max={5} step={0.25} stepPage={2} precision={2} defaultValue={[1.25,5,-1,2][j%4]}
 readOnly={j%4===2} disabled={j%4===3} aria-invalid={i===6} aria-label={'Number '+i}
 onChange={(_,d)=>events.push(i+'='+String(d.value??d.displayValue))}/>;
 })}</FluentProvider>));
 return [...document.querySelectorAll('.fui-SpinButton')].map(el=>[el,...el.querySelectorAll('input,button,svg')].map(n=>{
 const {x,y,width,height}=n.getBoundingClientRect();return [n.tagName,x,y,width,height];
 }));
};
