import React from "react";
import {createRoot} from "react-dom/client";
import {flushSync} from "react-dom";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Button} from "@fluentui/react-components";

import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.getElementById('root'));
import {DismissRegular} from "@fluentui/react-icons";
window.show=({scheme,iconOnly})=>flushSync(()=>root.render(
  <FluentProvider theme={themes[scheme]} style={{width:720,height:504}}>
    {Array.from({length:45},(_,i)=>{
      const row=Math.floor(i/5);
      const size=['small','medium','large'][row%3];
      const appearance=['secondary','primary','outline','subtle','transparent'][i%5];
      const shape=['rounded','square','circular'][Math.floor(row/3)];
      return <div key={i} style={{position:'absolute',left:144*(i%5),top:56*row,width:144,height:56,
          display:'flex',alignItems:'center',justifyContent:'center'}}>
        <Button data-index={i} {...{size,appearance,shape}}
          {...(iconOnly?{'aria-label':'Dismiss',icon:<DismissRegular/>}:{children:'Save'})}/>
      </div>;
    })}
  </FluentProvider>));
