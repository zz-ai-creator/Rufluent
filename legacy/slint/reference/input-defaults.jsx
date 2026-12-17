import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Input,Textarea,SpinButton,Select} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
import {flushSync} from 'react-dom';
function Group({appearance}){
 const props=top=>({appearance,style:{position:'absolute',left:10,top,boxSizing:'border-box',minWidth:0,width:200,height:top===56?68:32}});
 return <>
   <Input {...props(12)} defaultValue="Alpha"/>
   <Textarea {...props(56)} defaultValue="Notes"/>
   <Select {...props(136)}><option>Local</option></Select>
   <SpinButton {...props(180)} defaultValue={42}/>
 </>;
}
const column=left=>({position:'absolute',left,top:0,width:220,height:224});
window.show=({scheme,rtl,mode,innerMode})=>flushSync(()=>root.render(
 <FluentProvider theme={themes[scheme]} dir={rtl?'rtl':'ltr'} overrides_unstable={{inputDefaultAppearance:mode}} style={{height:224}}>
  <div style={column(0)}><Group/></div>
  <FluentProvider style={column(220)}><Group/></FluentProvider>
  <FluentProvider style={column(440)} overrides_unstable={{inputDefaultAppearance:innerMode}}><Group/></FluentProvider>
  <div style={column(660)}><Group appearance={mode==='outline'?'filled-darker':'outline'}/></div>
 </FluentProvider>));
