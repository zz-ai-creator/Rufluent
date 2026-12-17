import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Toolbar,ToolbarGroup,ToolbarButton,ToolbarToggleButton,ToolbarDivider,ToolbarRadioGroup,ToolbarRadioButton} from '@fluentui/react-components';
import {Save20Regular,Delete20Regular,TextBold20Regular,TextItalic20Regular,TextAlignLeft20Regular,TextAlignRight20Regular,Copy20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({id,scheme,dark,rtl,vertical,size})=>{
 window.events=[];
 flushSync(()=>root.render(<FluentProvider key={id} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?'rtl':'ltr'} style={{height:vertical?400:100}}>
 <Toolbar aria-label="Format" vertical={vertical} size={size} style={{position:'absolute',top:20,left:20,right:vertical?undefined:20}}
 defaultCheckedValues={{style:['B'],align:['L']}} onCheckedValueChange={(_,d)=>events.push(d.name+d.checkedItems.join(''))}>
 <ToolbarGroup>
 <ToolbarButton aria-label="Save" icon={<Save20Regular/>} onClick={()=>events.push('save')}/>
 <ToolbarButton aria-label="Delete" icon={<Delete20Regular/>} disabled/>
 <ToolbarToggleButton aria-label="Bold" icon={<TextBold20Regular/>} name="style" value="B"/>
 <ToolbarToggleButton aria-label="Italic" icon={<TextItalic20Regular/>} name="style" value="I"/>
 </ToolbarGroup>
 <ToolbarDivider/>
 <ToolbarRadioGroup>
 <ToolbarRadioButton aria-label="Left" icon={<TextAlignLeft20Regular/>} name="align" value="L"/>
 <ToolbarRadioButton aria-label="Right" icon={<TextAlignRight20Regular/>} name="align" value="R"/>
 </ToolbarRadioGroup>
 <ToolbarButton aria-label="Copy" icon={<Copy20Regular/>} disabledFocusable/>
 </Toolbar></FluentProvider>));
 return [...document.querySelectorAll('button,.fui-Divider')].map(el=>{
 const {x,y,width,height}=el.getBoundingClientRect();
 return [el.ariaLabel||'divider',x,y,width,height];
 });
};
