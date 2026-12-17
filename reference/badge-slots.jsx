import React from 'react';
import {createRoot} from 'react-dom/client';
import {Badge,CounterBadge,FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme} from '@fluentui/react-components';
import {CheckmarkRegular} from '@fluentui/react-icons';
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));
window.show=items=>root.render(items.map(({scheme,rtl,after,size,mode,width,icon},i)=>{
  const Component=mode===0?Badge:CounterBadge;
  const counter=mode?{count:mode===2?215:0,dot:mode===3}:{};
  return <FluentProvider key={i} dir={rtl?'rtl':'ltr'} theme={themes[scheme]} style={{height:48}}>
    <Component data-test={i} size={size} icon={icon?<CheckmarkRegular/>:undefined}
      iconPosition={after?'after':'before'} {...counter}>
      <span data-child="" style={{flex:'none',width,height:4,background:'currentColor'}}/>
    </Component>
  </FluentProvider>;
}));
