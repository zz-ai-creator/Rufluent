import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,webDarkTheme,SearchBox} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.edits=[];
window.show=(dark=false,appearance='outline',rtl=false)=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:300}}>
 {['small','medium','large'].map((size,i)=>['','Rufluent','Disabled','Read only','Invalid'].map((value,j)=>
 <SearchBox key={i+'-'+j} size={size} appearance={appearance} placeholder="Search" defaultValue={value}
 disabled={j===2} readOnly={j===3} aria-invalid={j===4} aria-label="Search"
 onChange={(_,d)=>edits.push(d.value)} style={{position:'absolute',left:16+i*260,top:16+j*56,width:236}}/>))}
 </FluentProvider>);
show();
