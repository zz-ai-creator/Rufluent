import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,InfoLabel,InfoButton,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));

import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,size,standalone,required,info,top})=>root.render(
 <FluentProvider theme={scheme!=null?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:250}}>
 <div style={{position:"absolute",left:150,width:260,top}}>
 {standalone?<InfoButton size={size} info={info} style={{verticalAlign:"top"}}/>:<InfoLabel size={size} required={required} info={info}>Name</InfoLabel>}
 </div>
 <Button style={{position:"absolute",left:220,top:205,width:100}}>Next</Button>
 </FluentProvider>);
