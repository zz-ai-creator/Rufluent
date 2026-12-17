import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Toolbar,ToolbarButton,ToolbarRadioGroup,ToolbarRadioButton} from '@fluentui/react-components';
import {Save20Regular,Copy20Regular,TextAlignLeft20Regular,TextAlignRight20Regular,TextAlignCenter20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
function Demo({scheme,dark,rtl,size}){
 const [value,setValue]=React.useState('Left');
 return <FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:240}}>
 <Toolbar aria-label="Format" size={size} style={{position:'absolute',left:20,top:20,right:20,padding:0}}
 checkedValues={{align:[value]}} onCheckedValueChange={(_,d)=>{
 const next=d.checkedItems[0];events.push(next);if(next!=='Center')setValue(next);
 }}>
 <ToolbarRadioGroup aria-label="Alignment">
 {[['Left',TextAlignLeft20Regular],['Center',TextAlignCenter20Regular],['Right',TextAlignRight20Regular]].map(([label,Icon])=>
 <ToolbarRadioButton key={label} aria-label={label} name="align" value={label} icon={<Icon/>}/>)}
 </ToolbarRadioGroup>
 </Toolbar>
 <Toolbar style={{position:'absolute',left:20,top:96,right:20,padding:0}}>
 {['small','medium','large'].map(s=><ToolbarButton key={s} size={s} vertical icon={<Save20Regular/>}>Save</ToolbarButton>)}
 <ToolbarButton vertical disabled icon={<Copy20Regular/>}>Copy</ToolbarButton>
 </Toolbar></FluentProvider>;
}
window.show=o=>{
 window.events=[];flushSync(()=>root.render(<Demo key={o.id} {...o}/>));
 return [...document.querySelectorAll('button')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.ariaLabel||el.textContent,x,y,width,height];
 });
};
