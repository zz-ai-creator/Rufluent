import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Input} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
import {flushSync} from 'react-dom';
import {Search20Regular,Dismiss20Regular} from '@fluentui/react-icons';
window.show=({scheme,rtl,appearance,disabled,icons,auto})=>flushSync(()=>root.render(
 <FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:180}}>
 {['small','medium','large'].map((size,i)=>['USD','','USD'].map((before,j)=>
 <Input key={i+'-'+j} size={size} appearance={appearance} disabled={disabled}
   contentBefore={before?(icons?<Search20Regular/>:before):undefined}
   contentAfter={j?(icons?<Dismiss20Regular/>:'kg'):undefined} defaultValue="123"
   style={{position:'absolute',left:j*240+10,top:i*60+10,width:auto?undefined:220}}/>))}
 </FluentProvider>));
