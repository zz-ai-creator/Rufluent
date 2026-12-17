import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Button,ToggleButton,CompoundButton,MenuButton,SplitButton} from '@fluentui/react-components';
const examples=[Button,ToggleButton,CompoundButton,MenuButton,SplitButton];
window.actions=[];
window.show=(dark=false,appearance='secondary',disabled=false,shape='rounded',checked)=>root.render(
 <FluentProvider theme={dark?webDarkTheme:webLightTheme} style={{width:900,height:340}}>
 {['small','medium','large'].map((size,i)=>examples.map((C,j)=>
 <div key={i+'-'+j+'-'+checked} style={{position:'absolute',left:16+j*178,top:16+i*106}}>
 <C {...{size,shape,appearance,disabled}} {...(j===1?{checked,onClick:()=>actions.push(j)}:j===2?{secondaryContent:'Save a copy',onClick:()=>actions.push(j)}:j===4?{menuButton:{'aria-label':'Options',onClick:()=>actions.push('menu')},primaryActionButton:{onClick:()=>actions.push('primary')}}:{onClick:()=>actions.push(j)})}>Save</C>
 </div>))}
 </FluentProvider>);
const root=createRoot(document.getElementById('root'));
show();
