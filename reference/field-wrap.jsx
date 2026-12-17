import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Field} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,rtl,horizontal,messages})=>root.render(<FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:540}}>
 {['small','medium','large'].map((size,i)=>['Project display name','Review project details','Default file location'].map((label,j)=>
 <Field key={i+'-'+j} size={size} label={messages?'Name':label} required={!messages&&j>0}
 validationMessage={messages?['Please enter a longer project name','This name is already in use','The new project name is available'][j]:undefined}
 validationState={messages?['error','warning','success'][j]:undefined}
 hint={messages?'Choose a name for this workspace':'Settings'} orientation={horizontal?'horizontal':'vertical'}
 style={{position:'absolute',left:10+i*320,top:10+j*176,width:horizontal?300:messages?172:132}}>
 <div className="control" style={{height:[24,32,40][i],background:'var(--colorNeutralBackground3)'}}/>
 </Field>))}
 </FluentProvider>);
