import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Field} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
import {Warning12Filled} from '@fluentui/react-icons';
root.render(<>{themes.map((theme,t)=><div key={t} style={{height:48,position:'relative',background:theme.colorNeutralBackground1}}>
 {Array.from({length:12},(_,i)=>{
  const variant=i%6;
  return <FluentProvider key={i} theme={theme} dir={i>=6?'rtl':'ltr'}
   style={{position:'absolute',left:i*64+4,top:0,width:56}}>
   <Field validationState={['error','warning','success','none','error','warning'][variant]}
    validationMessage={variant>=4?'':'Aa'}
    validationMessageIcon={variant===3?<Warning12Filled/>:variant===5?null:undefined}>
    <div style={{height:24}}/>
   </Field>
  </FluentProvider>;
 })}
</div>)}</>);
