import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Tooltip,Button} from "@fluentui/react-components";
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,preview,id,dark,rtl,side,arrow,inverted,caption,top})=>root.render(
 <FluentProvider key={id} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:240}}>
 <Tooltip visible={preview} content={caption} positioning={side} relationship="description" withArrow={arrow} appearance={inverted?"inverted":"normal"}>
 <Button style={{position:"absolute",left:200,top,width:100}}>Details</Button>
 </Tooltip>
 <Button style={{position:"absolute",left:380,top:194,width:100}}>Next</Button>
 </FluentProvider>);
