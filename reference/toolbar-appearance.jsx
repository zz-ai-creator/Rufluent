import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Toolbar,ToolbarGroup,ToolbarButton,ToolbarToggleButton,ToolbarDivider,ToolbarRadioGroup,ToolbarRadioButton} from '@fluentui/react-components';
import {Save20Regular,Delete20Regular,TextBold20Regular,TextItalic20Regular,TextAlignLeft20Regular,TextAlignRight20Regular,Copy20Regular} from '@fluentui/react-icons';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,appearance,kind,checked,disabled,id,automatic})=>{
 const Button=[ToolbarButton,ToolbarToggleButton,ToolbarRadioButton][kind];
 const button=<Button appearance={appearance} disabled={disabled} {...(kind?{name:'choice',value:'x'}:{})}
    icon={<Save20Regular/>}>Save</Button>;
 flushSync(()=>root.render(<FluentProvider key={id} theme={themes[scheme]}>
   <Toolbar {...{[automatic?'defaultCheckedValues':'checkedValues']:{choice:checked?['x']:[]}}}>
     {kind===2?<ToolbarRadioGroup>{button}</ToolbarRadioGroup>:button}
   </Toolbar>
 </FluentProvider>));
};
