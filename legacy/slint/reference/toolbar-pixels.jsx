import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Toolbar,ToolbarGroup,ToolbarButton,ToolbarToggleButton,ToolbarDivider,ToolbarRadioGroup,ToolbarRadioButton} from '@fluentui/react-components';
import {Save20Regular,Delete20Regular,TextBold20Regular,TextItalic20Regular,TextAlignLeft20Regular,TextAlignRight20Regular,Copy20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=scheme=>{
 flushSync(()=>root.render(<FluentProvider key={scheme} theme={themes[scheme]} style={{height:228}}>
   {['subtle','primary','transparent'].map((appearance,i)=>
    <div key={appearance} style={{position:'absolute',left:16,top:18+i*64,height:56,width:648,display:'flex',alignItems:'center'}}>
      <span style={{width:112,flexShrink:0}}>{['Subtle','Primary','Transparent'][i]}</span>
      <Toolbar style={{width:536,boxSizing:"border-box"}} checkedValues={{style:['B'],align:['L']}}>
        <ToolbarButton appearance={appearance} icon={<Save20Regular/>}>Save</ToolbarButton>
        <ToolbarToggleButton appearance={appearance} name="style" value="B" icon={<TextBold20Regular/>}>Bold</ToolbarToggleButton>
        <ToolbarDivider/>
        <ToolbarRadioGroup>
          <ToolbarRadioButton appearance={appearance} name="align" value="L" icon={<TextAlignLeft20Regular/>}>Left</ToolbarRadioButton>
          <ToolbarRadioButton appearance={appearance} name="align" value="R" icon={<TextAlignRight20Regular/>}>Right</ToolbarRadioButton>
        </ToolbarRadioGroup>
        <ToolbarButton disabled appearance={appearance} icon={<Copy20Regular/>}>Copy</ToolbarButton>
      </Toolbar>
    </div>)}
 </FluentProvider>));
 return [...document.querySelectorAll('button,.fui-Divider')].map(el=>{
   const {x,y,width,height}=el.getBoundingClientRect();
   return [el.textContent||'divider',x,y,width,height];
 });
};
