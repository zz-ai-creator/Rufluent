import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Label} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,rtl})=>root.render(<FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:320}}>
 {['small','medium','large'].map((size,i)=>Array.from({length:8},(_,j)=>
 <Label key={i+'-'+j} size={size} weight={j===2||j===6?'semibold':'regular'}
   required={j===6?"(required)":j>0&&j!==4} disabled={j===3||j===7}
   style={{position:'absolute',[rtl?'right':'left']:rtl?404-i*196:12+i*196,top:8+j*40,width:j<4?184:'max-content'}}>
   {j%2===0?'Name':'Location'}</Label>))}
 </FluentProvider>);
