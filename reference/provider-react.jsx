import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider as Provider,Body1,Caption1,Link,Badge,Button,
webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme} from '@fluentui/react-components';
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme];
const rect=(left,top,width,height)=>({position:'absolute',left,top,width,height});
function Card({top=0}){
 return <div data-card="" style={rect(0,top,240,150)}>
  <Body1 align="start" style={rect(16,12,208,20)}>Project settings</Body1>
  <Caption1 align="start" style={rect(16,36,208,16)}>Shared workspace</Caption1>
  <Link style={rect(16,64)}>Learn more</Link>
  <Badge style={rect(140,64)}>New</Badge>
  <Button style={rect(16,100)}>Save</Button>
 </div>
}
const root=createRoot(document.getElementById('root'));
window.show=({i,r})=>root.render(<Provider theme={themes[i]} dir={r?'rtl':'ltr'} style={rect(0,0,720,300)}>
 <Card/><Card top={150}/>
 <Provider theme={themes[0]} dir="ltr" style={rect(240,0,240,300)}>
  <Card/>
  <Provider theme={themes[6]} style={rect(0,150,240,150)}><Card/></Provider>
 </Provider>
 <Provider style={rect(480,0,240,300)}>
  <Card/>
  <Provider theme={themes[2]} dir="ltr" style={rect(0,150,240,150)}><Card/></Provider>
 </Provider>
</Provider>);
