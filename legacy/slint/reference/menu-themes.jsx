import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,MenuList,MenuItem,MenuItemLink,MenuItemCheckbox,MenuItemRadio} from '@fluentui/react-components';
import variants from '../tokens/variants.json';
const root=createRoot(document.getElementById('root'));

const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({id,scheme,rtl,marked})=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:252}}>
 <MenuList hasCheckmarks style={{position:'absolute',left:24,top:20,width:252}}
 onCheckedValueChange={(_,d)=>window.events+=d.name+"="+d.checkedItems.join(",")+"/"} defaultCheckedValues={{grid:marked?['grid']:[],size:[marked?'roomy':'compact']}}>
 <MenuItemLink href="#guide" secondaryContent="F1">Guide</MenuItemLink>
 <MenuItemCheckbox name="grid" value="grid">Grid</MenuItemCheckbox>
 <MenuItemRadio name="size" value="compact">Compact</MenuItemRadio>
 <MenuItemRadio name="size" value="roomy">Roomy</MenuItemRadio>
 <MenuItem disabled>Locked</MenuItem><MenuItem>Close</MenuItem>
 </MenuList></FluentProvider>);
