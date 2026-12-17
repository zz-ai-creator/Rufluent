import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {FluentProvider,webLightTheme,Toolbar,ToolbarRadioButton,ToolbarRadioGroup,ToolbarToggleButton} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.changes=[];
window.show=({rtl,controlled,order,style,align})=>flushSync(()=>root.render(
 <FluentProvider theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
  <Toolbar {...{[controlled?'checkedValues':'defaultCheckedValues']:{style:[...style],align:[...align]}}}
    onCheckedValueChange={(_,d)=>window.changes.push([d.name,d.checkedItems])}>
   {[...order].filter(v=>'abcx'.includes(v)).map(v=><ToolbarToggleButton key={v} name="style" value={v}>{v}</ToolbarToggleButton>)}
   <ToolbarRadioGroup>
    {[...order].filter(v=>'lr'.includes(v)).map(v=><ToolbarRadioButton key={v} name="align" value={v}>{v}</ToolbarRadioButton>)}
   </ToolbarRadioGroup>
  </Toolbar>
 </FluentProvider>));
