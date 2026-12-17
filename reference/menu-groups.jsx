import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,MenuList,MenuItem,MenuGroupHeader,MenuDivider,MenuGroupContextProvider,MenuTriggerContextProvider} from '@fluentui/react-components';
import variants from '../tokens/variants.json';
const root=createRoot(document.getElementById('root'));

const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({id,scheme,rtl,branch})=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:252}}>
 <MenuList style={{position:'absolute',left:24,top:20,width:252}}>
 <div role="group" aria-labelledby="files-label">
 <MenuGroupContextProvider value={{headerId:'files-label'}}>
 <MenuGroupHeader>Files</MenuGroupHeader>
 <MenuTriggerContextProvider value={branch}>
 <MenuItem>Recent</MenuItem><MenuItem hasSubmenu={false}>Save</MenuItem>
 </MenuTriggerContextProvider>
 </MenuGroupContextProvider>
 </div>
 <MenuDivider/>
 <div role="group" aria-labelledby="tools-label">
 <MenuGroupContextProvider value={{headerId:'tools-label'}}>
 <MenuGroupHeader>Tools</MenuGroupHeader>
 <MenuItem>Export</MenuItem>
 <MenuTriggerContextProvider value={true}><MenuItem disabled>Format</MenuItem></MenuTriggerContextProvider>
 </MenuGroupContextProvider>
 </div>
 </MenuList></FluentProvider>);
