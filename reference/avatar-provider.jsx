import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,AvatarGroup,AvatarGroupItem,AvatarGroupPopover} from '@fluentui/react-components';
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));

const names=['Ada Lovelace','Grace Hopper','Alan Turing'];
const members=names.map(name=><AvatarGroupItem key={name} name={name} initials={name[0]}/>);
window.show=({scheme,rtl})=>root.render(
 <FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:616}}>
 {[16,20,24,28,32,36,48,56,64,72,96].map((size,j)=>
 ['spread','stack','pie','more'].map((layout,k)=>
 <AvatarGroup key={j+'-'+k} size={size} layout={k===3?undefined:layout} style={{position:'absolute',left:[12,368,694,826][k],top:[8,34,64,98,136,178,224,282,348,422,504][j]}}>
 {k===3?<AvatarGroupPopover>{members}</AvatarGroupPopover>:members}
 </AvatarGroup>))}
 </FluentProvider>);
