import React from 'react';
import {createRoot} from 'react-dom/client';
import {FluentProvider,webLightTheme,Toolbar,ToolbarRadioButton,ToolbarRadioGroup,ToolbarToggleButton} from '@fluentui/react-components';
const root=createRoot(document.getElementById('root'));
window.show=({controlled,rtl,padding})=>{
 const initial={style:['c','a'],align:['l']};
 window.changes=[];
 root.render(<FluentProvider theme={webLightTheme} dir={rtl?'rtl':'ltr'}>
   <Toolbar {...{[controlled?'checkedValues':'defaultCheckedValues']:initial}}
     onCheckedValueChange={(_,d)=>window.changes.push([d.name,d.checkedItems])}>
     {['a','b','c'].map(v=><ToolbarToggleButton key={v} name="style" value={v}>{v}</ToolbarToggleButton>)}
     <ToolbarRadioGroup>
       {['l','r'].map(v=><ToolbarRadioButton key={v} name="align" value={v}>{v}</ToolbarRadioButton>)}
     </ToolbarRadioGroup>
     {Array.from({length:padding},(_,i)=><ToolbarToggleButton key={i} disabled name="extra" value={'x'+i}>x</ToolbarToggleButton>)}
   </Toolbar>
 </FluentProvider>);
};
