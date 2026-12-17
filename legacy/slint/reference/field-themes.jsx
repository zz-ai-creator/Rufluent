import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Field,Input} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=(start,appearance)=>root.render(<>
 {['small','medium','large'].map((size,i)=><FluentProvider key={i} theme={themes[start+i]} style={{position:'absolute',left:i*330,width:330,height:600}}>
 {['none','error','warning','success','none'].map((validationState,j)=>
 <Field key={i+'-'+j} {...{size,validationState}} label="Name" required={j===1} hint="Shown in your profile"
 validationMessage={['','Required','Check spelling','Available',''][j]} style={{position:'absolute',left:15,top:12+j*116,width:300}}>
 <Input appearance={appearance} disabled={j===4} placeholder="Enter name" defaultValue={['','','Taylor','Alex','Robin'][j]} />
 </Field>)}</FluentProvider>)}</>);
