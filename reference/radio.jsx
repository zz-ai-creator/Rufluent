import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,Radio,RadioGroup} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.changes=[];
window.show=(dark,rtl=false)=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:480}}>
 {['vertical','horizontal','horizontal-stacked'].map((layout,i)=>['day','night',undefined].map((checked,j)=>
 <RadioGroup key={String(dark)+i+j} layout={layout} disabled={j===1} defaultValue={checked}
 aria-label="Appearance" onChange={(_,d)=>changes.push(d.value)}
 style={{position:'absolute',left:16+j*328,top:16+i*154}}>
 {['Day','Night','System','Auto'].map((label,k)=><Radio key={k} label={label} value={label.toLowerCase()} disabled={k===2?true:undefined}/>)}
 </RadioGroup>))}
 </FluentProvider>);
show(false);
