import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Field,Input,SearchBox,Select} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=(scheme,error)=>root.render(<FluentProvider theme={themes[scheme]} style={{height:360}}>
 {['small','medium','large'].map((size,i)=>['Name','Filter','Location'].map((label,j)=>
 <Field key={i+'-'+j} size={size} label={label} required={error} hint="Project settings" validationMessage={error?'Required':undefined}
 style={{position:'absolute',left:15+i*330,top:12+j*116,width:300}}>
 {j===0?<Input placeholder="Enter name"/>:j===1?<SearchBox placeholder="Search"/>:<Select><option>Local</option><option>Cloud</option></Select>}
 </Field>))}
 </FluentProvider>);
